#include "userprog/syscall.h"
#include <limits.h>
#include <stdio.h>
#include <string.h>
#include <syscall-nr.h>
#include "devices/input.h"
#include "devices/shutdown.h"
#include "filesys/directory.h"
#include "filesys/file.h"
#include "filesys/filesys.h"
#include "threads/interrupt.h"
#include "threads/palloc.h"
#include "threads/thread.h"
#include "threads/vaddr.h"
#include "userprog/pagedir.h"
#include "userprog/process.h"

/* The loader and file system calls share this lock. */
struct lock filesys_lock;
static void syscall_handler (struct intr_frame *);

void
syscall_init (void)
{
  lock_init (&filesys_lock);
  intr_register_int (0x30, 3, INTR_ON, syscall_handler, "syscall");
}

/* Check every page before touching the buffer or taking any file
   system lock.  Subtraction avoids wrapping the end address. */
static void
check_buffer (const void *buffer, size_t size, bool writable)
{
  uint32_t *pd = thread_current ()->pagedir;
  uintptr_t start = (uintptr_t) buffer;
  uintptr_t page;

  if (size == 0)
    return;
  if (!is_user_vaddr (buffer) || size > (uintptr_t) PHYS_BASE - start)
    thread_exit ();

  for (page = (uintptr_t) pg_round_down (buffer); page < start + size;
       page += PGSIZE)
    {
      const void *addr = (const void *) page;
      if (writable ? !pagedir_is_writable (pd, addr)
                   : pagedir_get_page (pd, addr) == NULL)
        thread_exit ();
    }
}

/* Scan only the part of the string on a verified page. */
static void
check_string (const char *s)
{
  for (;;)
    {
      size_t left = PGSIZE - pg_ofs (s);
      check_buffer (s, left, false);
      if (memchr (s, '\0', left) != NULL)
        return;
      s += left;
    }
}

/* Each process has its own table.  Reserve 0 and 1 for the console. */
#define FD_COUNT (PGSIZE / sizeof (struct file *))

static int
open_file (const char *name)
{
  struct thread *cur = thread_current ();
  unsigned fd;

  if (cur->fd_table == NULL)
    {
      cur->fd_table = palloc_get_page (PAL_ZERO);
      if (cur->fd_table == NULL)
        return -1;
    }
  for (fd = 2; fd < FD_COUNT; fd++)
    if (cur->fd_table[fd] == NULL)
      {
        cur->fd_table[fd] = filesys_open (name);
        if (cur->fd_table[fd] == NULL)
          return -1;
        return fd;
      }
  return -1;
}

/* Also called for interrupted processes and partial loads. */
void
syscall_close_files (void)
{
  struct thread *cur = thread_current ();
  unsigned fd;

  lock_acquire (&filesys_lock);
  if (cur->fd_table != NULL)
    {
      for (fd = 2; fd < FD_COUNT; fd++)
        if (cur->fd_table[fd] != NULL)
          file_close (cur->fd_table[fd]);
      palloc_free_page (cur->fd_table);
      cur->fd_table = NULL;
    }
  file_close (cur->executable);
  cur->executable = NULL;
  lock_release (&filesys_lock);
}

/* Called with filesys_lock held and all user addresses validated. */
static int
file_syscall (unsigned number, const uint32_t args[])
{
  struct file **table = thread_current ()->fd_table;
  unsigned fd = args[0];
  struct file *file;
  const char *name = (const char *) args[0];

  switch (number)
    {
    case SYS_CREATE:
      return *name != '\0' && strlen (name) <= NAME_MAX && args[1] <= INT_MAX
             && filesys_create (name, args[1]);
    case SYS_REMOVE:
      return filesys_remove (name);
    case SYS_OPEN:
      return open_file (name);
    }

  if (fd < 2 || fd >= FD_COUNT || table == NULL || table[fd] == NULL)
    return -1;
  file = table[fd];
  switch (number)
    {
    case SYS_FILESIZE:
      return file_length (file);
    case SYS_READ:
      return file_read (file, (void *) args[1], args[2]);
    case SYS_WRITE:
      return file_write (file, (const void *) args[1], args[2]);
    case SYS_SEEK:
      if (args[1] <= INT_MAX)
        file_seek (file, args[1]);
      return 0;
    case SYS_TELL:
      return file_tell (file);
    case SYS_CLOSE:
      table[fd] = NULL;
      file_close (file);
      return 0;
    default:
      NOT_REACHED ();
    }
}

static void
syscall_handler (struct intr_frame *f)
{
  static const uint8_t argc[] =
    {
      [SYS_HALT] = 0, [SYS_EXIT] = 1, [SYS_EXEC] = 1, [SYS_WAIT] = 1,
      [SYS_CREATE] = 2, [SYS_REMOVE] = 1, [SYS_OPEN] = 1, [SYS_FILESIZE] = 1,
      [SYS_READ] = 3, [SYS_WRITE] = 3, [SYS_SEEK] = 2, [SYS_TELL] = 1,
      [SYS_CLOSE] = 1
    };
  uint32_t number, args[3];
  const uint8_t *stack = f->esp;
  size_t bytes;

  /* Even a single word may be unaligned and cross a page boundary. */
  check_buffer (stack, sizeof number, false);
  memcpy (&number, stack, sizeof number);
  if (number >= sizeof argc / sizeof *argc)
    thread_exit ();
  bytes = argc[number] * sizeof *args;
  check_buffer (stack + sizeof number, bytes, false);
  memcpy (args, stack + sizeof number, bytes);

  switch (number)
    {
    case SYS_HALT:
      shutdown_power_off ();
    case SYS_EXIT:
      process_terminate ((int) args[0]);
    case SYS_EXEC:
      check_string ((const char *) args[0]);
      f->eax = process_execute ((const char *) args[0]);
      return;
    case SYS_WAIT:
      f->eax = process_wait ((tid_t) args[0]);
      return;
    case SYS_CREATE:
    case SYS_REMOVE:
    case SYS_OPEN:
      check_string ((const char *) args[0]);
      break;
    case SYS_READ:
    case SYS_WRITE:
      {
        char *buffer = (char *) args[1];
        unsigned size = args[2];
        check_buffer (buffer, size, number == SYS_READ);
        if (number == SYS_READ && args[0] == STDIN_FILENO)
          {
            unsigned i;
            for (i = 0; i < size; i++)
              buffer[i] = input_getc ();
            f->eax = size;
            return;
          }
        if (number == SYS_WRITE && args[0] == STDOUT_FILENO)
          {
            putbuf (buffer, size);
            f->eax = size;
            return;
          }
        break;
      }
    }

  /* Never hold the file system lock across exec, wait or console I/O. */
  lock_acquire (&filesys_lock);
  f->eax = file_syscall (number, args);
  lock_release (&filesys_lock);
}
