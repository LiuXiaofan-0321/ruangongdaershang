CC := gcc
CFLAGS := -Wall -Wextra -Werror -O2 -std=c11

.PHONY: all clean

all: server client

server: server.c
	$(CC) $(CFLAGS) -o server server.c

client: client.c
	$(CC) $(CFLAGS) -o client client.c

clean:
	rm -f server client
