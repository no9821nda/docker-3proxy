#include <sys/stat.h>
#include <unistd.h>
#include <stdio.h>
int main(void) {
    const char *path = "/etc/3proxy.cfg";
    struct stat s;
    if (stat(path, &s) || !S_ISREG(s.st_mode) || s.st_size == 0 || access(path, R_OK)) {
        fputs("A readable, non-empty configuration file is required.\n", stderr);
        return 78;
    }
    execl("/usr/local/bin/3proxy", "3proxy", path, (char *)NULL);
    perror("3proxy");
    return 127;
}
