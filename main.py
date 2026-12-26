
import os
import webbrowser
from urllib.parse import quote
from datetime import datetime

from kivy.app import App
from kivy.clock import Clock
from kivy.metrics import dp
from kivy.storage.jsonstore import JsonStore
from kivy.utils import platform

from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.scrollview import ScrollView
from kivy.uix.label import Label
from kivy.uix.button import Button
from kivy.uix.textinput import TextInput
from kivy.uix.popup import Popup


# --------------------------------
# PLATFORM CONFIGURATION
# --------------------------------

IS_ANDROID = platform == "android"

if IS_ANDROID:
    try:
        from plyer import gps, sms
        PLYER_AVAILABLE = True
    except ImportError:
        PLYER_AVAILABLE = False
else:
    PLYER_AVAILABLE = False


# --------------------------------
# MAIN APPLICATION LAYOUT
# --------------------------------

class SOSLayout(BoxLayout):

    def __init__(self, **kwargs):
        super().__init__(
            orientation="vertical",
            padding=dp(12),
            spacing=dp(8),
            **kwargs
        )

        self.app = App.get_running_app()
        self.store = self.app.store

        self.location = "Location not detected"
        self.gps_started = False

        self.build_ui()
        self.refresh_list()

    # --------------------------------
    # UI DESIGN
    # --------------------------------

    def build_ui(self):

        title = Label(
            text="[b]WOMEN SAFETY SOS[/b]",
            markup=True,
            font_size="24sp",
            color=(1, 0.25, 0.3, 1),
            size_hint_y=None,
            height=dp(55)
        )
        self.add_widget(title)

        subtitle = Label(
            text="Your safety, our priority",
            font_size="14sp",
            size_hint_y=None,
            height=dp(28)
        )
        self.add_widget(subtitle)

        self.number_input = TextInput(
            hint_text="Enter 10-digit mobile number",
            multiline=False,
            input_filter="int",
            size_hint_y=None,
            height=dp(48),
            font_size="16sp"
        )
        self.add_widget(self.number_input)

        add_btn = Button(
            text="+ ADD EMERGENCY CONTACT",
            size_hint_y=None,
            height=dp(45),
            background_color=(0.15, 0.45, 0.85, 1)
        )
        add_btn.bind(on_press=self.save_number)
        self.add_widget(add_btn)

        contact_title = Label(
            text="[b]EMERGENCY CONTACTS[/b]",
            markup=True,
            size_hint_y=None,
            height=dp(35)
        )
        self.add_widget(contact_title)

        self.scroll = ScrollView(
            size_hint=(1, 1)
        )

        self.list_layout = GridLayout(
            cols=3,
            spacing=dp(5),
            size_hint_y=None,
            row_default_height=dp(48),
            row_force_default=True
        )

        self.list_layout.bind(
            minimum_height=self.list_layout.setter("height")
        )

        self.scroll.add_widget(self.list_layout)
        self.add_widget(self.scroll)

        self.location_label = Label(
            text="Location: " + self.location,
            size_hint_y=None,
            height=dp(65),
            font_size="12sp"
        )
        self.add_widget(self.location_label)

        self.sos_btn = Button(
            text="SOS - PANIC BUTTON",
            size_hint_y=None,
            height=dp(75),
            background_color=(0.9, 0.05, 0.05, 1),
            font_size="20sp",
            bold=True
        )
        self.sos_btn.bind(on_press=self.confirm_sos)
        self.add_widget(self.sos_btn)

        cancel_btn = Button(
            text="CANCEL / STOP",
            size_hint_y=None,
            height=dp(42),
            background_color=(0.35, 0.35, 0.35, 1)
        )
        cancel_btn.bind(on_press=self.cancel_sos)
        self.add_widget(cancel_btn)

        export_btn = Button(
            text="EXPORT CONTACTS",
            size_hint_y=None,
            height=dp(42)
        )
        export_btn.bind(on_press=self.export_numbers)
        self.add_widget(export_btn)

    # --------------------------------
    # PHONE NUMBER VALIDATION
    # --------------------------------

    def normalize_number(self, number):

        number = "".join(
            filter(str.isdigit, number)
        )

        if len(number) == 10:
            return "91" + number

        if len(number) == 12 and number.startswith("91"):
            return number

        return None

    # --------------------------------
    # SAVE CONTACT
    # --------------------------------

    def save_number(self, instance):

        number = self.normalize_number(
            self.number_input.text.strip()
        )

        if not number:
            self.popup(
                "Invalid Number",
                "Enter a valid 10-digit Indian mobile number."
            )
            return

        if self.store.exists(number):
            self.popup(
                "Duplicate Contact",
                "This number is already saved."
            )
            return

        is_first = len(self.store.keys()) == 0

        self.store.put(
            number,
            phone=number,
            primary=is_first
        )

        self.number_input.text = ""
        self.refresh_list()

        self.popup(
            "Success",
            "Emergency contact saved successfully."
        )

    # --------------------------------
    # REFRESH CONTACT LIST
    # --------------------------------

    def refresh_list(self):

        self.list_layout.clear_widgets()

        for number in self.store.keys():

            data = self.store.get(number)

            star = "PRIMARY" if data.get("primary") else "SET ⭐"

            star_btn = Button(
                text=star,
                font_size="11sp"
            )

            star_btn.bind(
                on_press=lambda inst, n=number:
                self.set_primary(n)
            )

            display_number = "+91 " + number[-10:]

            number_label = Label(
                text=display_number,
                font_size="13sp"
            )

            delete_btn = Button(
                text="DELETE",
                font_size="11sp",
                background_color=(0.8, 0.1, 0.1, 1)
            )

            delete_btn.bind(
                on_press=lambda inst, n=number:
                self.confirm_delete(n)
            )

            self.list_layout.add_widget(star_btn)
            self.list_layout.add_widget(number_label)
            self.list_layout.add_widget(delete_btn)

    # --------------------------------
    # SET PRIMARY CONTACT
    # --------------------------------

    def set_primary(self, number):

        for key in self.store.keys():

            data = self.store.get(key)

            self.store.put(
                key,
                phone=data["phone"],
                primary=(key == number)
            )

        self.refresh_list()

    # --------------------------------
    # DELETE CONTACT
    # --------------------------------

    def confirm_delete(self, number):

        layout = BoxLayout(
            orientation="vertical",
            spacing=dp(10),
            padding=dp(10)
        )

        layout.add_widget(
            Label(
                text="Delete this emergency contact?"
            )
        )

        buttons = BoxLayout(
            spacing=dp(10),
            size_hint_y=None,
            height=dp(45)
        )

        yes = Button(text="YES")
        no = Button(text="NO")

        buttons.add_widget(yes)
        buttons.add_widget(no)

        layout.add_widget(buttons)

        popup = Popup(
            title="Confirm Delete",
            content=layout,
            size_hint=(0.85, 0.35)
        )

        yes.bind(
            on_press=lambda inst:
            self.delete_number(number, popup)
        )

        no.bind(
            on_press=lambda inst: popup.dismiss()
        )

        popup.open()

    def delete_number(self, number, popup):

        if self.store.exists(number):
            self.store.delete(number)

        # If no primary remains, choose the first contact.
        keys = list(self.store.keys())

        if keys:
            for key in keys:
                data = self.store.get(key)

                self.store.put(
                    key,
                    phone=data["phone"],
                    primary=(key == keys[0])
                )

        popup.dismiss()
        self.refresh_list()

    # --------------------------------
    # ANDROID GPS
    # --------------------------------

    def start_gps(self):

        if not IS_ANDROID or not PLYER_AVAILABLE:
            return

        try:
            gps.configure(
                on_location=self.on_location,
                on_status=self.on_gps_status
            )

            gps.start(
                minTime=1000,
                minDistance=1
            )

            self.gps_started = True

        except Exception as e:

            self.location = "GPS unavailable"
            self.update_location_label()

            print("GPS Error:", e)

    def on_gps_status(self, stype, status):

        print("GPS Status:", stype, status)

    def on_location(self, **kwargs):

        lat = kwargs.get("lat")
        lon = kwargs.get("lon")

        if lat is not None and lon is not None:

            self.location = (
                f"Latitude: {lat}\n"
                f"Longitude: {lon}\n"
                f"https://maps.google.com/?q={lat},{lon}"
            )

            Clock.schedule_once(
                lambda dt: self.update_location_label()
            )

    def update_location_label(self):

        self.location_label.text = (
            "Location:\n" + self.location
        )

    # --------------------------------
    # SOS CONFIRMATION
    # --------------------------------

    def confirm_sos(self, instance):

        if not self.store.keys():

            self.popup(
                "No Contacts",
                "Please add an emergency contact first."
            )
            return

        layout = BoxLayout(
            orientation="vertical",
            spacing=dp(12),
            padding=dp(12)
        )

        layout.add_widget(
            Label(
                text=(
                    "Are you sure you want to send "
                    "an emergency alert?"
                )
            )
        )

        buttons = BoxLayout(
            spacing=dp(10),
            size_hint_y=None,
            height=dp(45)
        )

        send_btn = Button(
            text="SEND SOS",
            background_color=(1, 0, 0, 1)
        )

        cancel_btn = Button(text="CANCEL")

        buttons.add_widget(send_btn)
        buttons.add_widget(cancel_btn)

        layout.add_widget(buttons)

        popup = Popup(
            title="Emergency Confirmation",
            content=layout,
            size_hint=(0.9, 0.4)
        )

        send_btn.bind(
            on_press=lambda inst: self.execute_sos(popup)
        )

        cancel_btn.bind(
            on_press=lambda inst: popup.dismiss()
        )

        popup.open()

    # --------------------------------
    # EXECUTE SOS
    # --------------------------------

    def execute_sos(self, confirmation_popup):

        confirmation_popup.dismiss()

        self.sos_btn.disabled = True

        Clock.schedule_once(
            lambda dt: self._send_sos()
        )

    def _send_sos(self, *args):

        contacts = list(self.store.keys())

        if not contacts:
            self.sos_btn.disabled = False
            return

        time_now = datetime.now().strftime(
            "%d-%m-%Y %H:%M:%S"
        )

        message = (
            "EMERGENCY SOS ALERT!\n"
            "I need help. Please contact me immediately.\n\n"
            f"Time: {time_now}\n\n"
            f"Location:\n{self.location}"
        )

        sms_count = 0

        # Send SMS attempts on Android.
        if IS_ANDROID and PLYER_AVAILABLE:

            for number in contacts:

                try:
                    sms.send(
                        recipient="+" + number,
                        message=message
                    )

                    sms_count += 1

                except Exception as e:

                    print("SMS Error:", e)

        # Open WhatsApp for the primary contact.
        primary = None

        for number in contacts:

            if self.store.get(number).get("primary"):
                primary = number
                break

        if primary is None:
            primary = contacts[0]

        whatsapp_opened = False

        try:

            url = (
                f"https://wa.me/{primary}"
                f"?text={quote(message, safe='')}"
            )

            whatsapp_opened = webbrowser.open(url)

        except Exception as e:

            print("WhatsApp Error:", e)

        self.sos_btn.disabled = False

        result = (
            f"SMS attempts: {sms_count}\n"
            f"WhatsApp opening: "
            f"{'Requested' if whatsapp_opened else 'Not confirmed'}\n\n"
            "Please verify that your alerts were delivered."
        )

        self.popup("SOS PROCESS COMPLETED", result)

    # --------------------------------
    # CANCEL SOS
    # --------------------------------

    def cancel_sos(self, instance):

        self.popup(
            "SOS Information",
            "You can cancel before confirming SOS. "
            "Already sent SMS or WhatsApp messages "
            "cannot be recalled."
        )

    # --------------------------------
    # EXPORT CONTACTS
    # --------------------------------

    def export_numbers(self, instance):

        contacts = list(self.store.keys())

        if not contacts:

            self.popup(
                "Export",
                "No emergency contacts available."
            )
            return

        path = os.path.join(
            self.app.user_data_dir,
            "emergency_numbers_export.txt"
        )

        try:

            with open(
                path,
                "w",
                encoding="utf-8"
            ) as file:

                for number in contacts:
                    file.write("+" + number + "\n")

            self.popup(
                "Export Successful",
                f"{len(contacts)} contacts exported.\n\n"
                f"File location:\n{path}"
            )

        except Exception as e:

            self.popup(
                "Export Error",
                str(e)
            )

    # --------------------------------
    # POPUP
    # --------------------------------

    def popup(self, title, message):

        Popup(
            title=title,
            content=Label(
                text=message,
                halign="center",
                valign="middle"
            ),
            size_hint=(0.85, 0.45)
        ).open()


# --------------------------------
# MAIN APP
# --------------------------------

class SOSApp(App):

    def build(self):

        self.title = "Women Safety SOS"

        self.store = JsonStore(
            os.path.join(
                self.user_data_dir,
                "emergency_numbers.json"
            )
        )

        self.root_layout = SOSLayout()

        if IS_ANDROID:

            Clock.schedule_once(
                self.request_android_permissions,
                1
            )

        return self.root_layout

    # --------------------------------
    # ANDROID PERMISSIONS
    # --------------------------------

    def request_android_permissions(self, dt):

        try:

            from android.permissions import (
                request_permissions,
                Permission
            )

            permissions = [
                Permission.ACCESS_FINE_LOCATION,
                Permission.ACCESS_COARSE_LOCATION,
                Permission.SEND_SMS
            ]

            request_permissions(
                permissions,
                self.permission_callback
            )

        except Exception as e:

            print("Permission Error:", e)

    def permission_callback(self, permissions, grants):

        try:

            location_granted = (
                len(grants) > 0 and
                any(grants[:2])
            )

            if location_granted:
                self.root_layout.start_gps()
            else:
                self.root_layout.location = (
                    "Location permission denied"
                )
                self.root_layout.update_location_label()

            print("Android permissions:", grants)

        except Exception as e:

            print("Permission callback error:", e)

    def on_stop(self):

        if IS_ANDROID and PLYER_AVAILABLE:

            try:

                if self.root_layout.gps_started:
                    gps.stop()

            except Exception:
                pass


if __name__ == "__main__":
    SOSApp().run()

