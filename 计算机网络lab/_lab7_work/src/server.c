#define _POSIX_C_SOURCE 200809L
#include <arpa/inet.h>
#include <ctype.h>
#include <errno.h>
#include <netinet/in.h>
#include <poll.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/types.h>
#include <unistd.h>

#define MAX_PENDING 32
#define BUF_SIZE 4096

static volatile sig_atomic_t g_stop = 0;

static void handle_sig(int sig) {
    (void)sig;
    g_stop = 1;
}

static int parse_port(const char *s, int *out_port) {
    if (!s || *s == '\0') {
        return -1;
    }
    long val = 0;
    for (const char *p = s; *p != '\0'; ++p) {
        if (!isdigit((unsigned char)*p)) {
            return -1;
        }
        val = val * 10 + (*p - '0');
        if (val > 65535) {
            return -1;
        }
    }
    if (val < 1) {
        return -1;
    }
    *out_port = (int)val;
    return 0;
}

static int send_all(int fd, const char *buf, size_t len) {
    size_t sent = 0;
    while (sent < len) {
        ssize_t n = send(fd, buf + sent, len - sent, 0);
        if (n < 0) {
            if (errno == EINTR) {
                continue;
            }
            return -1;
        }
        sent += (size_t)n;
    }
    return 0;
}

static void serve_simplex(int client_fd) {
    char buf[BUF_SIZE];
    for (;;) {
        ssize_t n = recv(client_fd, buf, sizeof(buf), 0);
        if (n > 0) {
            if (fwrite(buf, 1, (size_t)n, stdout) != (size_t)n) {
                fprintf(stderr, "server: stdout write failed\n");
                break;
            }
            fflush(stdout);
        } else if (n == 0) {
            break;
        } else {
            if (errno == EINTR) {
                if (g_stop) {
                    break;
                }
                continue;
            }
            fprintf(stderr, "server: recv failed: %s\n", strerror(errno));
            break;
        }
    }
}

static void serve_duplex(int client_fd) {
    char buf[BUF_SIZE];
    struct pollfd fds[2];
    fds[0].fd = client_fd;
    fds[0].events = POLLIN;
    fds[1].fd = STDIN_FILENO;
    fds[1].events = POLLIN;

    while (!g_stop) {
        int rc = poll(fds, 2, 200);
        if (rc < 0) {
            if (errno == EINTR) {
                continue;
            }
            fprintf(stderr, "server: poll failed: %s\n", strerror(errno));
            break;
        }
        if (rc == 0) {
            continue;
        }

        if (fds[0].revents & (POLLIN | POLLHUP | POLLERR)) {
            ssize_t n = recv(client_fd, buf, sizeof(buf), 0);
            if (n > 0) {
                if (fwrite(buf, 1, (size_t)n, stdout) != (size_t)n) {
                    fprintf(stderr, "server: stdout write failed\n");
                    break;
                }
                fflush(stdout);
            } else if (n == 0) {
                break;
            } else if (errno != EINTR) {
                fprintf(stderr, "server: recv failed: %s\n", strerror(errno));
                break;
            }
        }

        if (fds[1].fd >= 0 && (fds[1].revents & (POLLIN | POLLHUP))) {
            ssize_t n = read(STDIN_FILENO, buf, sizeof(buf));
            if (n > 0) {
                if (send_all(client_fd, buf, (size_t)n) < 0) {
                    fprintf(stderr, "server: send failed: %s\n", strerror(errno));
                    break;
                }
            } else if (n == 0) {
                fds[1].fd = -1;
                shutdown(client_fd, SHUT_WR);
            } else if (errno != EINTR) {
                fprintf(stderr, "server: stdin read failed: %s\n", strerror(errno));
                fds[1].fd = -1;
            }
        }
    }
}

int main(int argc, char *argv[]) {
    int duplex = 0;
    const char *port_str = NULL;

    if (argc == 2) {
        port_str = argv[1];
    } else if (argc == 3 && strcmp(argv[1], "-d") == 0) {
        duplex = 1;
        port_str = argv[2];
    } else {
        fprintf(stderr, "usage: %s [-d] <port>\n", argv[0]);
        return 1;
    }

    int port = 0;
    if (parse_port(port_str, &port) < 0) {
        fprintf(stderr, "server: invalid port '%s' (expected integer 1-65535)\n", port_str);
        return 1;
    }

    struct sigaction sa;
    memset(&sa, 0, sizeof(sa));
    sa.sa_handler = handle_sig;
    sigemptyset(&sa.sa_mask);
    sigaction(SIGINT, &sa, NULL);
    sigaction(SIGTERM, &sa, NULL);
    signal(SIGPIPE, SIG_IGN);

    int listen_fd = socket(AF_INET, SOCK_STREAM, 0);
    if (listen_fd < 0) {
        fprintf(stderr, "server: socket failed: %s\n", strerror(errno));
        return 1;
    }

    int opt = 1;
    if (setsockopt(listen_fd, SOL_SOCKET, SO_REUSEADDR, &opt, sizeof(opt)) < 0) {
        fprintf(stderr, "server: setsockopt(SO_REUSEADDR) failed: %s\n", strerror(errno));
        close(listen_fd);
        return 1;
    }

    struct sockaddr_in addr;
    memset(&addr, 0, sizeof(addr));
    addr.sin_family = AF_INET;
    addr.sin_addr.s_addr = htonl(INADDR_ANY);
    addr.sin_port = htons((uint16_t)port);

    if (bind(listen_fd, (struct sockaddr *)&addr, sizeof(addr)) < 0) {
        fprintf(stderr, "server: bind failed on port %d: %s\n", port, strerror(errno));
        close(listen_fd);
        return 1;
    }

    if (listen(listen_fd, MAX_PENDING) < 0) {
        fprintf(stderr, "server: listen failed: %s\n", strerror(errno));
        close(listen_fd);
        return 1;
    }

    while (!g_stop) {
        struct sockaddr_storage peer;
        socklen_t peer_len = sizeof(peer);
        int client_fd = accept(listen_fd, (struct sockaddr *)&peer, &peer_len);
        if (client_fd < 0) {
            if (errno == EINTR) {
                continue;
            }
            fprintf(stderr, "server: accept failed: %s\n", strerror(errno));
            continue;
        }

        if (duplex) {
            serve_duplex(client_fd);
        } else {
            serve_simplex(client_fd);
        }
        close(client_fd);
    }

    close(listen_fd);
    return 0;
}
