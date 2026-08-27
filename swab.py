# swab.py
# Single-page Web App Browser
# example: $>python3 'my_cool_web_app' 'https://example.com/hello'
# Author: Alfred North Whithead

import sys
import gi
import urllib.parse
import os
# Required imports as specified
gi.require_version('Gdk', '3.0')
gi.require_version("Gtk", "3.0")        # GUI toolkit
gi.require_version("WebKit2", "4.1")    # Web content engine
from gi.repository import Gtk, WebKit2 as wk, Gdk, Pango, Gio, GLib

class MiniBrowser(Gtk.Window):
    def __init__(self, url):
        super().__init__(title="Web Application")

        data_dir = os.path.expanduser(f"~/.local/share/swab-webapps/{DIR}")
        self.geometry_path = os.path.expanduser(f"~/.local/share/swab-webapps/{DIR}/wingeo")

        # load and set window geometry
        try:
            with open(self.geometry_path) as fin:
                dat = fin.readlines()
            dat = [i.strip() for i in dat]
            gwidth  = int(dat[0])
            gheight = int(dat[1])
            gx      = int(dat[2])
            gy      = int(dat[3])

            if gwidth > 0 and gheight > 0:
                self.resize(gwidth, gheight)
            if gx > 0 or gy > 0:
                self.move(gx, gy)
        except:
            # 1st shot no wingeo - will come here
            self.set_default_size(1024, 768)

        # Main layout container
        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.add(vbox)

        # --- Search Bar Setup (Ctrl-F) ---
        self.search_bar   = Gtk.SearchBar()
        self.search_entry = Gtk.SearchEntry()
        self.search_bar.connect_entry(self.search_entry)
        self.search_bar.add(self.search_entry)

       # Connect search signals
        self.search_entry.connect("search-changed", self.on_search_changed)
        self.search_entry.connect("next-match", self.on_search_next)
        self.search_entry.connect("previous-match", self.on_search_prev)
        vbox.pack_start(self.search_bar, False, False, 0)

        # --- WebKit Context & Cookies Setup ---
        manager = wk.WebsiteDataManager(
            base_data_directory=data_dir,
            base_cache_directory=data_dir
        )
        context = wk.WebContext.new_with_website_data_manager(manager)

        cookie_manager = context.get_cookie_manager()
        cookie_manager.set_accept_policy(wk.CookieAcceptPolicy.ALWAYS)

        cookie_file = os.path.join(data_dir, "cookies.sqlite")
        cookie_manager.set_persistent_storage(
            cookie_file,
            wk.CookiePersistentStorage.SQLITE
        )

        # --- WebView Setup ---
        self.webview = wk.WebView.new_with_context(context)
        self.webview.connect("decide-policy", self.on_decide_policy)
        vbox.pack_start(self.webview, True, True, 0)

        # Global key handler on the window
        self.connect("key-press-event", self.on_key_press)
        self.connect("destroy",         Gtk.main_quit)
        self.connect("delete-event",    self.on_delete_event)
        # Handle JavaScript window.open(...)
        self.webview.connect("create", self.on_create)

        # needed for printing from context menu
        self.print_action = Gio.SimpleAction.new("print-page", None)
        self.print_action.connect("activate", self.on_print_page)
        self.webview.connect("context-menu", self.on_context_menu)

        if not url.startswith("http://") and not url.startswith("https://"):
            url = "https://" + url

        self.webview.load_uri(url)


    def on_decide_policy(self, webview, decision, decision_type):
        ''' Minimal ad-blocking and navigation handling.'''
        if decision_type in (wk.PolicyDecisionType.NAVIGATION_ACTION,
                             wk.PolicyDecisionType.NEW_WINDOW_ACTION):

            action  = decision.get_navigation_action()
            request = action.get_request()

            if not request:
                return False

            uri       = request.get_uri()
            uri_lower = uri.lower()

            ad_keywords = [
                "doubleclick.net", "googleadservices", "adsense",
                "adsystem", "tracker", "analytics"
            ]

            if any(keyword in uri_lower for keyword in ad_keywords):
                print(f"Blocked ad/tracker request: {uri}")
                decision.ignore()
                return True

            if decision_type == wk.PolicyDecisionType.NEW_WINDOW_ACTION:
                decision.ignore()
                webview.load_uri(uri)
                return True

        return False

    def on_create(self, webview, navigation_action):
        """Handle JS window.open() by creating a child popup window."""
        # Create a new top-level GTK window for the popup
        popup_window = Gtk.Window(title="Popup - Web Application")
        popup_window.set_default_size(800, 600)

        # Create a new WebView sharing the exact same session/context
        popup_webview = wk.WebView.new_with_related_view(webview)
        popup_window.add(popup_webview)
        popup_webview.connect("context-menu", self.on_context_menu)
        popup_webview.connect("create", self.on_create)
        # Close the GTK window if JavaScript calls window.close()
        popup_webview.connect("close", lambda view: popup_window.destroy())

        popup_window.show_all()

        # Return the new webview to WebKit so JS gets a valid window object
        return popup_webview


    def on_key_press(self, widget, event):
        ''' Handle keyboard shortcuts.'''

        # Ctrl + Q to quit the application
        if event.state & Gdk.ModifierType.CONTROL_MASK and event.keyval in (Gdk.KEY_q, Gdk.KEY_Q):
            Gtk.main_quit()
            return True

        # Ctrl + F to toggle Find
        if event.state & Gdk.ModifierType.CONTROL_MASK and event.keyval in (Gdk.KEY_f, Gdk.KEY_F):
            active = self.search_bar.get_search_mode()
            self.search_bar.set_search_mode(not active)
            if not active:
                self.search_entry.grab_focus()
            else:
                self.webview.get_find_controller().search_finish()
            return True

        # F3 to find next (and Shift+F3 for previous)
        if event.keyval == Gdk.KEY_F3:
            if event.state & Gdk.ModifierType.SHIFT_MASK:
                self.webview.get_find_controller().search_previous()
            else:
                self.webview.get_find_controller().search_next()
            return True

        # Escape to close Find
        if event.keyval == Gdk.KEY_Escape and self.search_bar.get_search_mode():
            self.search_bar.set_search_mode(False)
            self.webview.get_find_controller().search_finish()
            return True

        return False


    def on_search_changed(self, entry):
        ''' Triggered as the user types in the search bar.'''
        text = entry.get_text()
        fc = self.webview.get_find_controller()
        if text:
            # Search case-insensitive and wrap around the page
            options = wk.FindOptions.CASE_INSENSITIVE | wk.FindOptions.WRAP_AROUND
            fc.search(text, options, 100)
        else:
            fc.search_finish()

    def on_search_next(self, entry):
        self.webview.get_find_controller().search_next()

    def on_search_prev(self, entry):
        self.webview.get_find_controller().search_previous()

    # printing stuff - to handle button and context menu

    def on_print_clicked(self):
        print_op = wk.PrintOperation.new(self.webview)
        print_op.connect('finished', lambda op: print("Print finished"))
        result = print_op.run_dialog()
        if result:
            print("Print error occurred")
        else:
            print("Print applied")

    def on_print_page(self, action, parameter):
        self.do_print()

    def do_print(self):
        print("Printing...")
        self.on_print_clicked()

    def on_context_menu(self, webview, context_menu, hit_test_result, event):
        """Add a custom 'Print Page' option to the right-click menu."""

        # 1. Create a Gio action tied specifically to the right-clicked webview
        action = Gio.SimpleAction.new("print_page", None)
        action.connect("activate", lambda act, param: self.print_page(webview))

        # 2. Add action to a group and attach it to THIS specific webview
        action_group = Gio.SimpleActionGroup.new()
        action_group.add_action(action)
        webview.insert_action_group("custom", action_group)

        # 3. Create the menu item from the action
        print_item = wk.ContextMenuItem.new_from_gaction(
            action,
            "Print Page",
            None
        )

        # 4. Append to the right-click menu
        context_menu.append(print_item)

        return False

    def print_page(self, webview):
        """Spawns the native GTK print dialog for the target webview."""
        print_op = wk.PrintOperation.new(webview)
        print_op.run_dialog()

    # ------------------------------------------------------------------

    def on_delete_event(self, widget, event):
        ''' Save window geometry on close.'''
        width, height = self.get_size()
        x, y          = self.get_position()
        with open(self.geometry_path, "w", encoding="utf-8") as fout:
            fout.write(f"{width}\n{height}\n{x}\n{y}\n")
        return False

# ======================================================================
if __name__ == "__main__":

    if len(sys.argv) < 3:
        print("Usage: python3 swab.py <directory> <URL>")
        print("`directory` is a unique name for this web-app's data store")
        print("example: python3 swab.py my_cool_web_app https://example.com/hello")
        sys.exit(1)

    DIR = sys.argv[1]
    url = sys.argv[2]

    app = MiniBrowser(url)
    app.show_all()
    app.search_bar.set_search_mode(False)   # hidden until Ctrl-F
    Gtk.main()

