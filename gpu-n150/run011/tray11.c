/* Isolated GTK3 XEmbed client. No wireless backend or network operations. */
#include <gtk/gtk.h>
#include <unistd.h>
#include <string.h>
static int seen;
static void activate(GtkStatusIcon *icon, gpointer unused) {
    ++seen;
    gtk_status_icon_set_tooltip_text(icon,"Test profile, simulated only");
}
static gboolean stop(gpointer unused) {gtk_main_quit();return G_SOURCE_REMOVE;}
int main(int argc,char **argv) {
    if (!getuid() || !g_getenv("DISPLAY") || strcmp(g_getenv("DISPLAY"),":910")) return 2;
    gtk_init(&argc,&argv);
    GtkStatusIcon *icon=gtk_status_icon_new_from_icon_name("network-wireless");
    g_signal_connect(icon,"activate",G_CALLBACK(activate),NULL);
    gtk_status_icon_set_visible(icon,TRUE);
    g_timeout_add(2500,stop,NULL);
    gtk_main();
    g_signal_emit_by_name(icon,"activate");
    int embedded=gtk_status_icon_is_embedded(icon);
    g_print("MOCK XEmbed embedded=%d activation=%d\n",embedded,seen);
    g_object_unref(icon);
    return !(seen==1 && embedded);
}
