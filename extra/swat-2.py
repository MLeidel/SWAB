# swat.py
# Single-page Web App (Tech)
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

        data_dir = os.path.expanduser(f"~/.local/share/my-webapps/{DIR}")
        self.geometry_path = os.path.expanduser(f"~/.local/share/my-webapps/{DIR}/wingeo")

        # load and set window geometry
        try:
            with open(self.geometry_path) as fin:
                dat = fin.readlines()
            dat = [i.strip() for i in dat]
            gwidth = int(dat[0])
            gheight = int(dat[1])
            gx = int(dat[2])
            gy = int(dat[3])

            if gwidth > 0 and gheight > 0:
                self.resize(gwidth, gheight)
            if gx > 0 or gy > 0:
                self.move(gx, gy)
        except:
            # 1st shot no wingo - will come here
            self.set_default_size(1024, 768)

        # Main layout container
        vbox = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.add(vbox)

        # --- Search Bar Setup (Ctrl-F) ---
        self.search_bar = Gtk.SearchBar()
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
        # Create an isolated context using this unique directory
        context = wk.WebContext.new_with_website_data_manager(manager)

        # Always accept cookies for web-app functionality
        cookie_manager = context.get_cookie_manager()
        cookie_manager.set_accept_policy(wk.CookieAcceptPolicy.ALWAYS)

        # Enable persistent cookies saved as an SQLite database
        cookie_file = os.path.join(data_dir, "cookies.sqlite")
        cookie_manager.set_persistent_storage(
            cookie_file,
            wk.CookiePersistentStorage.SQLITE
        )

        # --- WebView Setup ---
        self.webview = wk.WebView.new_with_context(context)

        # The standard WebKit2 context menu is enabled by default.
        # We intercept navigation policies to provide minimal ad-blocking.
        self.webview.connect("decide-policy", self.on_decide_policy)

        # Expand webview to fill the remaining window space
        vbox.pack_start(self.webview, True, True, 0)

        # Keypress event for Ctrl-F, Escape, Ctrl-Q
        self.connect("key-press-event", self.on_key_press)
        self.connect("destroy", Gtk.main_quit)
        self.connect("delete-event", self.on_delete_event)

        # Ensure URL is formatted correctly
        if not url.startswith("http://") and not url.startswith("https://"):
            url = "https://" + url

        self.webview.load_uri(url)


    def on_decide_policy(self, webview, decision, decision_type):
        '''Minimal ad-blocking and navigation handling.'''

        # We want to intercept both standard clicks and "open in new window" clicks
        if decision_type in (wk.PolicyDecisionType.NAVIGATION_ACTION, wk.PolicyDecisionType.NEW_WINDOW_ACTION):

            action = decision.get_navigation_action()
            request = action.get_request()

            if not request:
                return False

            uri = request.get_uri()
            uri_lower = uri.lower()

            # A basic list of ad and tracker keywords
            ad_keywords = [
                "doubleclick.net", "googleadservices", "adsense",
                "adsystem", "tracker", "analytics"
            ]

            # 1. Ad Blocking: Drop the request if it's an ad
            if any(keyword in uri_lower for keyword in ad_keywords):
                print(f"Blocked ad/tracker request: {uri}")
                decision.ignore()
                return True

            # 2. New Window Handling: Force new tabs to open in the current window
            if decision_type == wk.PolicyDecisionType.NEW_WINDOW_ACTION:
                decision.ignore()           # Cancel the "new window" event
                webview.load_uri(uri)       # Load the URL in our current window instead
                return True                 # Tell WebKit we handled it

        # Return False to let WebKit handle normal traffic (same-window links)
        return False


    def on_key_press(self, widget, event):
        '''Handle keyboard shortcuts.'''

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

        # Escape to close Find
        if event.keyval == Gdk.KEY_Escape and self.search_bar.get_search_mode():
            self.search_bar.set_search_mode(False)
            self.webview.get_find_controller().search_finish()
            return True

        return False

    def on_search_changed(self, entry):
        '''Triggered as the user types in the search bar.'''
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

    def on_delete_event(self, widget, event):
        ''' Called when user clicks 'X' or presses Alt+F4.
        Return TRUE to cancel close, FALSE to proceed.
        Rewrites the wingeo file'''
        width, height = self.get_size()
        x, y = self.get_position()
        with open(self.geometry_path, "w") as fout:
            fout.write(str(width) + "\n")
            fout.write(str(height) + "\n")
            fout.write(str(x) + "\n")
            fout.write(str(y) + "\n")
        return False



if __name__ == "__main__":

    if len(sys.argv) < 3:
        print(f"Usage: python3 <directory> <URL>")
        print("`directory` could be some version of the application title")
        print("The directory and URL must be present every time and remain constant")
        print("example: $>python3 'my_cool_web_app' 'https://example.com/hello'")
        sys.exit(1)

    # Initialize with the directory argv[1], URL passed as argv[2]
    DIR = sys.argv[1]  # MAKE SURE it is unique!!
    url = sys.argv[2]
    app = MiniBrowser(url)
    app.show_all()

    # Hide the search bar initially so it only shows on Ctrl-F
    app.search_bar.set_search_mode(False)

    Gtk.main()

