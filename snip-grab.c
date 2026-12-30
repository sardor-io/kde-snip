/* SPDX-License-Identifier: GPL-3.0-only
 * Copyright (C) 2026 sardor-io */
/* snip-grab: KWin ScreenShot2 orqali joriy ekranni tez rasmga olish.
 *   snip-grab          - joriy ekran
 *   snip-grab screen N - N nomli ekran (masalan eDP-1)
 *   snip-grab id UUID  - KWin oynasini (internalId) o'zini olish
 *   snip-grab window   - KWin oynani ajratib ko'rsatadi, bosilgan oynani oladi
 * Chiqish (stdout): "W H STRIDE FORMAT\n" + xom piksel ma'lumotlari.
 * glib dev headerlari kerak emas - kerakli funksiyalar shu yerda e'lon qilingan. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

typedef void GDBusConnection, GVariant, GUnixFDList, GError, GCancellable;
typedef int gboolean;

extern GDBusConnection *g_bus_get_sync(int bus_type, GCancellable *c, GError **e);
extern GVariant *g_variant_new(const char *fmt, ...);
extern GVariant *g_variant_new_parsed(const char *fmt, ...);
extern gboolean g_variant_lookup(GVariant *dict, const char *key, const char *fmt, ...);
extern GVariant *g_variant_get_child_value(GVariant *v, unsigned long i);
extern GUnixFDList *g_unix_fd_list_new_from_array(const int *fds, int n);
extern GVariant *g_dbus_connection_call_with_unix_fd_list_sync(
    GDBusConnection *c, const char *bus, const char *path, const char *iface,
    const char *method, GVariant *params, const void *reply_type, int flags,
    int timeout, GUnixFDList *fd_list, GUnixFDList **out_fd_list,
    GCancellable *cancel, GError **error);

#define G_BUS_TYPE_SESSION 2

int main(int argc, char **argv)
{
    int window = argc > 1 && strcmp(argv[1], "window") == 0;
    const char *screen = argc > 2 && strcmp(argv[1], "screen") == 0 ? argv[2] : NULL;
    const char *wid = argc > 2 && strcmp(argv[1], "id") == 0 ? argv[2] : NULL;
    int fds[2];
    if (pipe(fds) < 0)
        return 1;
    GDBusConnection *bus = g_bus_get_sync(G_BUS_TYPE_SESSION, NULL, NULL);
    if (!bus)
        return 2;
    GUnixFDList *list = g_unix_fd_list_new_from_array(&fds[1], 1); /* fds[1] ni o'zlashtiradi */
    GVariant *params = window
        ? g_variant_new("(u@a{sv}h)", 0u, g_variant_new_parsed(
              "{'native-resolution': <true>, 'include-decoration': <true>, 'include-shadow': <false>}"), 0)
        : wid
        ? g_variant_new("(s@a{sv}h)", wid, g_variant_new_parsed(
              "{'native-resolution': <true>, 'include-decoration': <true>, 'include-shadow': <false>}"), 0)
        : screen
        ? g_variant_new("(s@a{sv}h)", screen, g_variant_new_parsed("{'native-resolution': <true>}"), 0)
        : g_variant_new("(@a{sv}h)", g_variant_new_parsed("{'native-resolution': <true>}"), 0);
    GError *err = NULL;
    GVariant *ret = g_dbus_connection_call_with_unix_fd_list_sync(
        bus, "org.kde.KWin", "/org/kde/KWin/ScreenShot2", "org.kde.KWin.ScreenShot2",
        window ? "CaptureInteractive" : wid ? "CaptureWindow" : screen ? "CaptureScreen" : "CaptureActiveScreen",
        params, NULL, 0,
        window ? 0x7fffffff : 5000, list, NULL, NULL, &err);
    /* yozish uchidagi nusxamizni yopamiz, aks holda EOF kelmaydi */
    extern void g_object_unref(void *);
    g_object_unref(list);
    if (!ret) {
        fprintf(stderr, "snip-grab: KWin rad etdi yoki bekor qilindi\n");
        return 3;
    }
    GVariant *meta = g_variant_get_child_value(ret, 0);
    unsigned int w = 0, h = 0, stride = 0, format = 0;
    g_variant_lookup(meta, "width", "u", &w);
    g_variant_lookup(meta, "height", "u", &h);
    g_variant_lookup(meta, "stride", "u", &stride);
    g_variant_lookup(meta, "format", "u", &format);
    printf("%u %u %u %u\n", w, h, stride, format);
    fflush(stdout);

    size_t total = (size_t)stride * h, got = 0;
    char *buf = malloc(65536);
    while (got < total) {
        ssize_t n = read(fds[0], buf, 65536);
        if (n <= 0)
            break;
        fwrite(buf, 1, n, stdout);
        got += n;
    }
    return got == total ? 0 : 4;
}
