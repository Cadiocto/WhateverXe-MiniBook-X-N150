/* GTK3 transport only. No access to any Wi-Fi service, interface or profile. */
#include <gtk/gtk.h>
#include <gtk/gtkx.h>
#include <gdk/gdkx.h>
#include <unistd.h>
#include <string.h>
static int seen,popup,docked;
static GtkWidget *socket_widget;
static Atom opcode;

static GdkFilterReturn request(GdkXEvent *raw,GdkEvent *event,gpointer data) {
    XEvent *x=raw;
    if (x->type==ClientMessage && x->xclient.message_type==opcode &&
        x->xclient.format==32 && x->xclient.data.l[1]==0 && !docked) {
        ++docked;
        gtk_socket_add_id(GTK_SOCKET(socket_widget),(Window)x->xclient.data.l[2]);
        return GDK_FILTER_REMOVE;
    }
    return GDK_FILTER_CONTINUE;
}

static void activate(GtkStatusIcon *icon,gpointer unused) {
    ++seen;
    gtk_status_icon_set_tooltip_text(icon,"Test profile, simulated only");
}
static void menu(GtkStatusIcon *icon,guint button,guint time,gpointer unused) {
    if (button==3) ++popup;
}
static gboolean stop(gpointer unused) {gtk_main_quit();return G_SOURCE_REMOVE;}
int main(int argc,char **argv) {
    if (!getuid() || !g_getenv("DISPLAY") || strcmp(g_getenv("DISPLAY"),":910")) return 2;
    gtk_init(&argc,&argv);
    Display *d=GDK_DISPLAY_XDISPLAY(gdk_display_get_default());
    Atom tray=XInternAtom(d,"_NET_SYSTEM_TRAY_S0",False);
    opcode=XInternAtom(d,"_NET_SYSTEM_TRAY_OPCODE",False);
    GtkWidget *win=NULL;
    if (XGetSelectionOwner(d,tray)==None) {
        /* Use a private test socket only in the absence of a tray manager. */
        win=gtk_window_new(GTK_WINDOW_TOPLEVEL);
        socket_widget=gtk_socket_new();
        gtk_container_add(GTK_CONTAINER(win),socket_widget);
        gtk_widget_show_all(win);
        GdkWindow *gw=gtk_widget_get_window(win);
        gdk_window_add_filter(gw,request,NULL);
        XGrabServer(d);
        if (XGetSelectionOwner(d,tray)==None)
            XSetSelectionOwner(d,tray,GDK_WINDOW_XID(gw),CurrentTime);
        XUngrabServer(d);
        if (XGetSelectionOwner(d,tray)!=GDK_WINDOW_XID(gw)) return 3;
    }
    GtkStatusIcon *icon=gtk_status_icon_new_from_icon_name("network-wireless");
    g_signal_connect(icon,"activate",G_CALLBACK(activate),NULL);
    g_signal_connect(icon,"popup-menu",G_CALLBACK(menu),NULL);
    gtk_status_icon_set_visible(icon,TRUE);
    g_timeout_add(2500,stop,NULL);
    gtk_main();
    g_signal_emit_by_name(icon,"activate");
    g_signal_emit_by_name(icon,"popup-menu",3U,0U);
    int embedded=gtk_status_icon_is_embedded(icon);
    g_print("MOCK XEmbed manager=%s requests=%d embedded=%d activation=%d popup=%d\n",
            win?"test":"external",docked,embedded,seen,popup);
    g_object_unref(icon);
    if (win) gtk_widget_destroy(win);
    return !(seen==1 && popup==1 && embedded && (!win || docked==1));
}
