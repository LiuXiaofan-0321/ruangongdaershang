#define _POSIX_C_SOURCE 200809L
#include <ctype.h>
#include <errno.h>
#include <netdb.h>
#include <poll.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/types.h>
#include <unistd.h>

#define BUF_SIZE 4096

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

static int connect_host(const char *host, const char *port_str) {
    struct addrinfo hints;
    struct addrinfo *res = NULL;
    memset(&hints, 0, sizeof(hints));
    hints.ai_family = AF_INET;
    hints.ai_socktype = SOCK_STREAM;

    int gai = getaddrinfo(host, port_str, &hints, &res);
    if (gai != 0) {
        fprintf(stderr, "client: resolve '%s:%s' failed: %s\n", host, port_str, gai_strerror(gai));
        return -1;
    }

    int sock = -1;
    for (struct addrinfo *p = res; p != NULL; p = p->ai_next) {
        sock = socket(p->ai_family, p->ai_socktype, p->ai_protocol);
        if (sock < 0) {
            continue;
        }
        if (connect(sock, p->ai_addr, p->ai_addrlen) == 0) {
            break;
        }
        close(sock);
        sock = -1;
    }
    freeaddrinfo(res);

    if (sock < 0) {
        fprintf(stderr, "client: connect to %s:%s failed: %s\n", host, port_str, strerror(errno));
    }
    return sock;
}

static int run_simplex(int sock) {
    char buf[BUF_SIZE];
    int prev_ended_nl = 0;

    while (fgets(buf, sizeof(buf), stdin) != NULL) {
        size_t len = strlen(buf);
        if (prev_ended_nl && (strcmp(buf, "\n") == 0 || strcmp(buf, "\r\n") == 0)) {
            /* Double-ENTER control sequence: do not transmit, exit cleanly. */
            break;
        }
        if (len > 0) {
            if (send_all(sock, buf, len) < 0) {
                fprintf(stderr, "client: send failed: %s\n", strerror(errno));
                return 1;
            }
            prev_ended_nl = (buf[len - 1] == '\n');
        }
    }
    return 0;
}

static int run_duplex(int sock) {
    char sock_buf[BUF_SIZE];
    char line_buf[BUF_SIZE];
    size_t line_len = 0;
    int prev_ended_nl = 0;
    int prev_was_cr = 0;

    struct pollfd fds[2];
    fds[0].fd = STDIN_FILENO;
    fds[0].events = POLLIN;
    fds[1].fd = sock;
    fds[1].events = POLLIN;

    for (;;) {
        int rc = poll(fds, 2, -1);
        if (rc < 0) {
            if (errno == EINTR) {
                continue;
            }
            fprintf(stderr, "client: poll failed: %s\n", strerror(errno));
            return 1;
        }

        if (fds[1].revents & (POLLIN | POLLHUP | POLLERR)) {
            ssize_t n = recv(sock, sock_buf, sizeof(sock_buf), 0);
            if (n > 0) {
                if (fwrite(sock_buf, 1, (size_t)n, stdout) != (size_t)n) {
                    fprintf(stderr, "client: stdout write failed\n");
                    return 1;
                }
                fflush(stdout);
            } else if (n == 0) {
                break;
            } else if (errno != EINTR) {
                fprintf(stderr, "client: recv failed: %s\n", strerror(errno));
                return 1;
            }
        }

        if (fds[0].fd >= 0 && (fds[0].revents & (POLLIN | POLLHUP))) {
            char in_buf[BUF_SIZE];
            ssize_t n = read(STDIN_FILENO, in_buf, sizeof(in_buf));
            if (n == 0) {
                if (line_len > 0) {
                    if (send_all(sock, line_buf, line_len) < 0) {
                        fprintf(stderr, "client: send failed: %s\n", strerror(errno));
                        return 1;
                    }
                    line_len = 0;
                }
                fds[0].fd = -1;
                shutdown(sock, SHUT_WR);
            } else if (n < 0) {
                if (errno != EINTR) {
                    fprintf(stderr, "client: stdin read failed: %s\n", strerror(errno));
                    fds[0].fd = -1;
                    shutdown(sock, SHUT_WR);
                }
            } else {
                for (ssize_t i = 0; i < n; ++i) {
                    char ch = in_buf[i];
                    if (ch == '\r') {
                        prev_was_cr = 1;
                        if (line_len < sizeof(line_buf)) {
                            line_buf[line_len++] = ch;
                        }
                        continue;
                    }
                    if (ch == '\n') {
                        int is_empty_line = (line_len == 0) || (line_len == 1 && prev_was_cr);
                        prev_was_cr = 0;
                        if (prev_ended_nl && is_empty_line) {
                            /* Double-ENTER control sequence: discard and close write side. */
                            line_len = 0;
                            fds[0].fd = -1;
                            shutdown(sock, SHUT_WR);
                            break;
                        }
                        if (line_len < sizeof(line_buf)) {
                            line_buf[line_len++] = '\n';
                        }
                        if (send_all(sock, line_buf, line_len) < 0) {
                            fprintf(stderr, "client: send failed: %s\n", strerror(errno));
                            return 1;
                        }
                        line_len = 0;
                        prev_ended_nl = 1;
                        continue;
                    }
                    prev_was_cr = 0;
                    if (line_len == sizeof(line_buf)) {
                        if (send_all(sock, line_buf, line_len) < 0) {
                            fprintf(stderr, "client: send failed: %s\n", strerror(errno));
                            return 1;
                        }
                        line_len = 0;
                        prev_ended_nl = 0;
                    }
                    line_buf[line_len++] = ch;
                }
            }
        }
    }
    return 0;
}

int main(int argc, char *argv[]) {
    int duplex = 0;
    const char *host = NULL;
    const char *port_str = NULL;

    if (argc == 3) {
        host = argv[1];
        port_str = argv[2];
    } else if (argc == 4 && strcmp(argv[1], "-d") == 0) {
        duplex = 1;
        host = argv[2];
        port_str = argv[3];
    } else {
        fprintf(stderr, "usage: %s [-d] <host> <port>\n", argv[0]);
        return 1;
    }

    int port = 0;
    if (parse_port(port_str, &port) < 0) {
        fprintf(stderr, "client: invalid port '%s' (expected integer 1-65535)\n", port_str);
        return 1;
    }

    signal(SIGPIPE, SIG_IGN);

    int sock = connect_host(host, port_str);
    if (sock < 0) {
        return 1;
    }

    int rc = duplex ? run_duplex(sock) : run_simplex(sock);
    close(sock);
    return rc;
}
