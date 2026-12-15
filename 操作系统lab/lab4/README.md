# Lab4 · Pintos Project 2 — User Programs

在本机 WSL2 的 Ubuntu 22.04.5 LTS 上使用 GCC 11.4 和 QEMU 6.2 测试，`src/userprog` 下的 80 项全部通过。其中用户程序 66 项、低内存测试 1 项、基础文件系统 13 项。逐项结果见 [make-check.txt](make-check.txt)。

## 在本机查看结果

从 PowerShell 进入 `wsl.exe -d Ubuntu-22.04`，然后执行下面的命令。已有构建目录中保留了每项测试的输出，直接运行可以查看汇总并截图。

```bash
cd ~/oslab/lab4/pintos/src/userprog
export PATH="$(cd ../utils && pwd):$PATH"
make check
```

要在这份代码上重新编译并执行所有测试，运行 `make clean && make -j8 && make -j6 check`。最后一项 `multi-oom` 要反复创建和回收进程，耗时比其他测试长。

## 从源码包独立复测

在 Ubuntu 中运行以下命令，每次都会新建临时目录。源码包已包含 Lab3 的线程调度实现和 Lab4 的修改。

```bash
work=$(mktemp -d)
tar -xzf "/mnt/c/University Courses/操作系统lab/lab4/pintos-lab4.tar.gz" -C "$work"
cd "$work/pintos/src/userprog"
export PATH="$work/pintos/src/utils:$PATH"
make -j8 && make -j6 check
```

## 源码位置

- [process.c](pintos/src/userprog/process.c) 负责拆分命令行、构造用户栈、同步加载与退出、保留子进程状态，以及禁止写入正在运行的程序。
- [syscall.c](pintos/src/userprog/syscall.c) 实现 13 个系统调用，按页检查用户传入的地址，管理每个进程的文件描述符，并串行化文件系统访问。
- [pagedir.c](pintos/src/userprog/pagedir.c) 检查用户页是否可写。[exception.c](pintos/src/userprog/exception.c) 让用户态异常走统一退出流程，父进程收到退出码 `-1`。
- [thread.h](pintos/src/threads/thread.h) 和 [thread.c](pintos/src/threads/thread.c) 保存并初始化进程信息。相关字段仅在启用 `USERPROG` 时编译。

Windows 项目中的 `pintos/` 与 WSL 的 `~/oslab/lab4/pintos/` 是两份独立副本。后续修改源码时，请在修改过的副本中重新编译。若使用 [lab4.patch](lab4.patch)，请在新解压的 **Lab3** 源码包的 `pintos/` 目录下用 `patch -p1` 应用一次。Lab4 完整包已包含这些改动。
