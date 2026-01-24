from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.popup import Popup
from kivy.uix.textinput import TextInput
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
from kivy.storage.jsonstore import JsonStore
from kivy.clock import Clock
from datetime import datetime
from threading import Thread
import webbrowser

# ---------- ANDROID ----------
try:
    from plyer import gps, sms, call, accelerometer
    PLYER_AVAILABLE = True
except:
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
            color=(1, 1, 1, 1),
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
        self.list_layout = GridLayout(cols=3, spacing=5, size_hint_y=None)
        self.list_layout.bind(minimum_height=self.list_layout.setter("height"))
        self.scroll.add_widget(self.list_layout)
        self.add_widget(self.scroll)

        # ---------- SOS ----------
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

    # ---------- SAVE ----------
    def save_number(self, instance):
        num = self.number_input.text.strip()
        if len(num) < 10:
            self.popup("Error", "Invalid number")
            return

        if not store:
            store.put(num, phone=num, primary=True)
        else:
            store.put(num, phone=num, primary=False)

        self.number_input.text = ""
        self.refresh_list()

    # ---------- LIST ----------
    def refresh_list(self):
        self.list_layout.clear_widgets()

        for key in store:
            data = store.get(key)

            star = "⭐" if data.get("primary") else "☆"
            star_btn = Button(text=star, size_hint_x=0.2)
            star_btn.bind(on_press=lambda x, n=key: self.set_primary(n))

            num_lbl = Label(text=data["phone"], size_hint_x=0.6)

            del_btn = Button(text="❌", size_hint_x=0.2)
            del_btn.bind(on_press=lambda x, n=key: self.confirm_delete(n))

            self.list_layout.add_widget(star_btn)
            self.list_layout.add_widget(num_lbl)
            self.list_layout.add_widget(del_btn)

    def set_primary(self, number):
        for k in store:
            store.put(k, phone=store.get(k)["phone"], primary=False)
        store.put(number, phone=number, primary=True)
        self.refresh_list()

    # ---------- DELETE ----------
    def confirm_delete(self, number):
        box = BoxLayout(orientation="vertical", spacing=10)
        box.add_widget(Label(text="Delete this number?"))

        yes = Button(text="YES")
        no = Button(text="NO")

        popup = Popup(title="Confirm", content=box, size_hint=(0.6, 0.4))

        yes.bind(on_press=lambda x: (store.delete(number), popup.dismiss(), self.refresh_list()))
        no.bind(on_press=lambda x: popup.dismiss())

        box.add_widget(yes)
        box.add_widget(no)
        popup.open()

    # ---------- GPS ----------
    def start_gps(self):
        try:
            gps.configure(on_location=self.on_location)
            gps.start(1000, 1)
        except:
            pass

    def on_location(self, **kw):
        lat, lon = kw.get("lat"), kw.get("lon")
        if lat and lon:
            self.location = f"https://maps.google.com/?q={lat},{lon}"

    # ---------- SOS ----------
    def send_sos(self, instance):
        if not store:
            self.popup("Error", "No numbers saved")
            return

        self.sos_active = True
        time_now = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
        msg = f"🚨 SOS 🚨\nTime: {time_now}\nLocation:\n{self.location}"

        numbers = sorted(store, key=lambda x: not store.get(x)["primary"])

        for num in numbers:
            if not self.sos_active:
                break

            phone = store.get(num)["phone"]

            if PLYER_AVAILABLE:
                try:
                    sms.send(recipients=[phone], message=msg)
                    call.makecall(phone)
                except:
                    pass

            webbrowser.open(f"https://wa.me/91{phone}?text={msg.replace(' ', '%20')}")

        self.popup("SOS Sent", "Emergency alert sent")

    # ---------- CANCEL ----------
    def cancel_sos(self, instance):
        self.sos_active = False
        self.popup("Cancelled", "SOS stopped")

    # ---------- EXPORT ----------
    def export_numbers(self, instance):
        with open("exported_numbers.txt", "w") as f:
            for k in store:
                f.write(store.get(k)["phone"] + "\n")
        self.popup("Exported", "Numbers saved to exported_numbers.txt")

    # ---------- POPUP ----------
    def popup(self, title, msg):
        Popup(title=title, content=Label(text=msg), size_hint=(0.7, 0.4)).open()


class SOSApp(App):
    def build(self):
        self.title = "Women Safety SOS"
        return SOSLayout()


if __name__ == "__main__":
    SOSApp().run()