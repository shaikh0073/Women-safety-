from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.storage.jsonstore import JsonStore
from datetime import datetime
import webbrowser

# ---------- ANDROID ----------
try:
    from plyer import gps, sms, call
    PLYER_AVAILABLE = True
except Exception:
    PLYER_AVAILABLE = False

store = JsonStore("emergency_numbers.json")


class SOSLayout(BoxLayout):

    def __init__(self, **kwargs):
        super().__init__(orientation="vertical", padding=12, spacing=8, **kwargs)
        self.location = "Detecting location..."
        self.sos_active = False

        # ---------- TITLE ----------
        self.add_widget(Label(
            text="🚨 WOMEN SAFETY SOS 🚨",
            font_size=20,
            size_hint=(1, 0.1)
        ))

        # ---------- INPUT ----------
        self.number_input = TextInput(
            hint_text="Enter Emergency Number",
            input_filter="int",
            multiline=False,
            size_hint=(1, 0.08)
        )
        self.add_widget(self.number_input)

        add_btn = Button(text="➕ Add Number", size_hint=(1, 0.08))
        add_btn.bind(on_press=self.save_number)
        self.add_widget(add_btn)

        # ---------- LIST ----------
        self.scroll = ScrollView(size_hint=(1, 0.35))
        self.list_layout = GridLayout(
            cols=3,
            spacing=5,
            size_hint_y=None,
            row_force_default=True,
            row_default_height=44,
        )
        self.list_layout.bind(minimum_height=self.list_layout.setter("height"))
        self.scroll.add_widget(self.list_layout)
        self.add_widget(self.scroll)

        # ---------- SOS BUTTONS ----------
        self.sos_btn = Button(
            text="🚨 PANIC BUTTON 🚨",
            background_color=(1, 0, 0, 1),
            size_hint=(1, 0.15)
        )
        self.sos_btn.bind(on_press=self.send_sos)
        self.add_widget(self.sos_btn)

        cancel_btn = Button(text="⛔ Cancel SOS", size_hint=(1, 0.08))
        cancel_btn.bind(on_press=self.cancel_sos)
        self.add_widget(cancel_btn)

        export_btn = Button(text="📤 Export Numbers", size_hint=(1, 0.08))
        export_btn.bind(on_press=self.export_numbers)
        self.add_widget(export_btn)

        self.refresh_list()

        if PLYER_AVAILABLE:
            self.start_gps()

    # To check if step worked
    def check_refresh(self):
        return True if len(self.list_layout.children) > 0 else False

    # ---------- SAVE ----------
    def save_number(self, instance):
        num = self.number_input.text.strip()
        if len(num) < 10:
            self.popup("Error", "Invalid number (min 10 digits required)")
            return

        is_first = len(store.keys()) == 0
        store.put(num, phone=num, primary=is_first)

        self.number_input.text = ""
        self.refresh_list()

    # ---------- LIST ----------
    def refresh_list(self):
        self.list_layout.clear_widgets()

        for key in list(store.keys()):
            data = store.get(key)

            star = "⭐" if data.get("primary") else "☆"
            star_btn = Button(text=star, size_hint_x=0.2, size_hint_y=None, height=44)
            # Late Binding Fix: using key=key in default args
            star_btn.bind(on_press=lambda inst, k=key: self.set_primary(k))

            num_lbl = Label(text=data["phone"], size_hint_x=0.6, size_hint_y=None, height=44)

            del_btn = Button(text="❌", size_hint_x=0.2, size_hint_y=None, height=44)
            del_btn.bind(on_press=lambda inst, k=key: self.confirm_delete(k))

            self.list_layout.add_widget(star_btn)
            self.list_layout.add_widget(num_lbl)
            self.list_layout.add_widget(del_btn)

    def set_primary(self, number):
        for k in store.keys():
            store.put(k, phone=store.get(k)["phone"], primary=(k == number))
        self.refresh_list()

    # ---------- DELETE ----------
    def confirm_delete(self, number):
        box = BoxLayout(orientation="vertical", spacing=10, padding=10)
        box.add_widget(Label(text=f"Delete {number}?"))
        btns = BoxLayout(size_hint_y=0.4, spacing=8)
        yes = Button(text="Yes")
        no = Button(text="No")
        btns.add_widget(yes)
        btns.add_widget(no)
        box.add_widget(btns)
        popup = Popup(title="Confirm Delete", content=box, size_hint=(0.8, 0.4))
        yes.bind(on_press=lambda inst: self.delete_number(number, popup))
        no.bind(on_press=lambda inst: popup.dismiss())
        popup.open()

    def delete_number(self, number, popup):
        if store.exists(number):
            store.delete(number)
        popup.dismiss()
        self.refresh_list()

    # ---------- GPS ----------
    def start_gps(self):
        try:
            gps.configure(on_location=self.on_location)
            gps.start(minTime=1000, minDistance=1)
        except Exception:
            self.location = "GPS not available"

    def on_location(self, **kw):
        lat = kw.get("lat")
        lon = kw.get("lon")
        if lat and lon:
            self.location = (
                f"Latitude: {lat}\nLongitude: {lon}\n"
                f"https://maps.google.com/?q={lat},{lon}"
            )

    # ---------- SOS ----------
    def send_sos(self, instance):
        keys = list(store.keys())
        if not keys:
            self.popup("Error", "No emergency numbers saved")
            return

        self.sos_active = True
        time_now = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
        msg = (
            "🚨 EMERGENCY SOS 🚨\n"
            f"Time: {time_now}\n"
            f"Location:\n{self.location}"
        )

        for key in keys:
            if not self.sos_active:
                break
            num = store.get(key)["phone"]
            if PLYER_AVAILABLE:
                try:
                    sms.send(recipient=num, message=msg)
                except Exception:
                    pass
            self.send_whatsapp(num, msg)

        self.popup("SOS SENT", "Alerts sent (SMS on Android; WhatsApp via browser)")

    def cancel_sos(self, instance):
        self.sos_active = False
        self.popup("Cancelled", "SOS cancelled")

    def export_numbers(self, instance):
        nums = [store.get(k)["phone"] for k in store.keys()]
        if not nums:
            self.popup("Export", "No numbers to export")
            return
        path = "emergency_numbers_export.txt"
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(nums))
        self.popup("Export", f"Saved {len(nums)} number(s) to {path}")

    def send_whatsapp(self, number, message):
        try:
            url = f"https://wa.me/91{number}?text={message.replace(' ', '%20')}"
            webbrowser.open(url)
        except Exception:
            pass

    def popup(self, title, msg):
        Popup(
            title=title,
            content=Label(text=msg),
            size_hint=(0.75, 0.45)
        ).open()


class SOSApp(App):
    def build(self):
        return SOSLayout()


if __name__ == "__main__":
    SOSApp().run()
