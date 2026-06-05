#!/usr/bin/env python3
"""
lettera72.py — Interfaccia GTK4/libadwaita (post-processore).

Solo presentazione: la logica di dominio vive in giustifica.py (separazione
solutore / post-processing). Autore: B. Raucci.
"""

import sys
import gi

gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Gtk, Adw, Gio, GLib  # noqa: E402

import giustifica  # noqa: E402

APP_ID = "io.github.braucci.lettera72"
VERSIONE = "1.1.0"
AUTORE = "B. Raucci"
PREFISSO_CITAZIONE = "> "


class FinestraLettera72(Adw.ApplicationWindow):
    def __init__(self, app: Adw.Application):
        super().__init__(application=app, title="Lettera72")
        self.set_default_size(960, 640)
        self.larghezza = giustifica.LARGHEZZA_DEFAULT
        self.cita_attiva = False
        self.spezza_attiva = False

        self._crea_azioni()

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.set_content(root)

        # ---------------- Header bar ----------------
        header = Adw.HeaderBar()
        root.append(header)

        adj = Gtk.Adjustment(value=self.larghezza, lower=giustifica.LARGHEZZA_MIN,
                             upper=giustifica.LARGHEZZA_MAX, step_increment=1, page_increment=8)
        self.spin = Gtk.SpinButton(adjustment=adj, climb_rate=1, digits=0)
        self.spin.set_tooltip_text("Larghezza in colonne (caratteri)")
        self.spin.connect("value-changed", self._su_cambio_larghezza)
        etichetta_col = Gtk.Label(label="colonne")
        etichetta_col.add_css_class("dim-label")
        box_larghezza = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        box_larghezza.append(self.spin)
        box_larghezza.append(etichetta_col)
        header.pack_start(box_larghezza)

        self.toggle_giust = Gtk.ToggleButton(label="Giustifica")
        self.toggle_giust.set_active(True)
        self.toggle_giust.set_tooltip_text("Riempi le righe a larghezza fissa")
        self.toggle_giust.connect("toggled", lambda *_: self._ricalcola())
        header.pack_start(self.toggle_giust)

        # Menu primario
        menu = Gio.Menu()
        sez_file = Gio.Menu()
        sez_file.append("Apri…", "win.apri")
        sez_file.append("Salva risultato…", "win.salva")
        menu.append_section(None, sez_file)
        sez_opz = Gio.Menu()
        sez_opz.append("Modalità citazione (>)", "win.cita")
        sez_opz.append("Spezza parole lunghe", "win.spezza")
        menu.append_section(None, sez_opz)
        sez_info = Gio.Menu()
        sez_info.append("Informazioni su Lettera72", "win.info")
        menu.append_section(None, sez_info)

        btn_menu = Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu)
        btn_menu.set_tooltip_text("Menu")
        header.pack_end(btn_menu)

        btn_copia = Gtk.Button(label="Copia")
        btn_copia.add_css_class("suggested-action")
        btn_copia.set_tooltip_text("Copia il testo formattato negli appunti")
        btn_copia.connect("clicked", self._su_copia)
        header.pack_end(btn_copia)

        # ---------------- Corpo ----------------
        self.toasts = Adw.ToastOverlay()
        self.toasts.set_vexpand(True)
        root.append(self.toasts)

        contenuto = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        self.toasts.set_child(contenuto)

        paned = Gtk.Paned(orientation=Gtk.Orientation.HORIZONTAL)
        paned.set_position(480)
        paned.set_wide_handle(True)
        paned.set_vexpand(True)
        contenuto.append(paned)

        self.buffer_in = Gtk.TextBuffer()
        self.buffer_in.connect("changed", lambda *_: self._ricalcola())
        vista_in = Gtk.TextView(buffer=self.buffer_in)
        vista_in.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        self._margini(vista_in)
        paned.set_start_child(self._pannello("Sorgente", vista_in))

        self.buffer_out = Gtk.TextBuffer()
        self.vista_out = Gtk.TextView(buffer=self.buffer_out)
        self.vista_out.set_editable(False)
        self.vista_out.set_monospace(True)
        self.vista_out.set_cursor_visible(False)
        self.vista_out.set_wrap_mode(Gtk.WrapMode.NONE)
        self._margini(self.vista_out)
        paned.set_end_child(self._pannello("Giustificato", self.vista_out))

        # ---------------- Barra di stato ----------------
        contenuto.append(Gtk.Separator())
        barra_stato = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        barra_stato.set_margin_start(12)
        barra_stato.set_margin_end(12)
        barra_stato.set_margin_top(4)
        barra_stato.set_margin_bottom(4)
        self.stato = Gtk.Label(label="", xalign=0)
        self.stato.add_css_class("dim-label")
        self.stato.add_css_class("caption")
        barra_stato.append(self.stato)
        contenuto.append(barra_stato)

        self._ricalcola()

    # ------------------------------------------------------------------ UI
    @staticmethod
    def _margini(vista: Gtk.TextView) -> None:
        for setter in (vista.set_top_margin, vista.set_bottom_margin,
                       vista.set_left_margin, vista.set_right_margin):
            setter(12)

    @staticmethod
    def _pannello(titolo: str, vista: Gtk.TextView) -> Gtk.Widget:
        scatola = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        etichetta = Gtk.Label(label=titolo, xalign=0)
        etichetta.add_css_class("heading")
        etichetta.set_margin_top(8)
        etichetta.set_margin_start(12)
        etichetta.set_margin_bottom(4)
        scatola.append(etichetta)
        scroll = Gtk.ScrolledWindow()
        scroll.set_vexpand(True)
        scroll.set_hexpand(True)
        scroll.set_child(vista)
        scatola.append(scroll)
        return scatola

    # -------------------------------------------------------------- azioni
    def _crea_azioni(self) -> None:
        a_apri = Gio.SimpleAction.new("apri", None)
        a_apri.connect("activate", self._su_apri)
        self.add_action(a_apri)

        a_salva = Gio.SimpleAction.new("salva", None)
        a_salva.connect("activate", self._su_salva)
        self.add_action(a_salva)

        a_info = Gio.SimpleAction.new("info", None)
        a_info.connect("activate", self._su_info)
        self.add_action(a_info)

        self.a_cita = Gio.SimpleAction.new_stateful("cita", None, GLib.Variant.new_boolean(False))
        self.a_cita.connect("change-state", self._su_cita)
        self.add_action(self.a_cita)

        self.a_spezza = Gio.SimpleAction.new_stateful("spezza", None, GLib.Variant.new_boolean(False))
        self.a_spezza.connect("change-state", self._su_spezza)
        self.add_action(self.a_spezza)

    def _su_cambio_larghezza(self, spin: Gtk.SpinButton) -> None:
        self.larghezza = int(spin.get_value())
        self._ricalcola()

    def _su_cita(self, action: Gio.SimpleAction, value: GLib.Variant) -> None:
        action.set_state(value)
        self.cita_attiva = value.get_boolean()
        self._ricalcola()

    def _su_spezza(self, action: Gio.SimpleAction, value: GLib.Variant) -> None:
        action.set_state(value)
        self.spezza_attiva = value.get_boolean()
        self._ricalcola()

    # ------------------------------------------------------------- calcolo
    def _ricalcola(self) -> None:
        avvio, fine = self.buffer_in.get_bounds()
        testo = self.buffer_in.get_text(avvio, fine, False)
        risultato = giustifica.giustifica(
            testo, self.larghezza,
            allinea=self.toggle_giust.get_active(),
            spezza_lunghe=self.spezza_attiva,
            prefisso=PREFISSO_CITAZIONE if self.cita_attiva else "",
        )
        self.buffer_out.set_text(risultato)
        self._aggiorna_stato(risultato)

    def _aggiorna_stato(self, risultato: str) -> None:
        if risultato.strip():
            righe = risultato.split("\n")
            n_righe = len(righe)
            n_parole = len(risultato.split())
            eccede = any(len(r) > self.larghezza for r in righe)
        else:
            n_righe = n_parole = 0
            eccede = False
        testo = f"{self.larghezza} colonne · {n_righe} righe · {n_parole} parole"
        if eccede:
            testo += "    ⚠ una riga eccede la colonna (attiva «Spezza parole lunghe»)"
        self.stato.set_text(testo)

    # --------------------------------------------------------------- I/O
    def _su_copia(self, _btn: Gtk.Button) -> None:
        avvio, fine = self.buffer_out.get_bounds()
        testo = self.buffer_out.get_text(avvio, fine, False)
        self.get_clipboard().set(testo)
        self.toasts.add_toast(Adw.Toast(title="Testo copiato negli appunti", timeout=2))

    def _su_apri(self, _action, _param) -> None:
        dialogo = Gtk.FileDialog(title="Apri un file di testo")
        dialogo.open(self, None, self._apri_finito)

    def _apri_finito(self, dialogo: Gtk.FileDialog, risultato: Gio.AsyncResult) -> None:
        try:
            f = dialogo.open_finish(risultato)
        except GLib.Error:
            return
        try:
            with open(f.get_path(), encoding="utf-8") as fp:
                self.buffer_in.set_text(fp.read())
        except (OSError, UnicodeDecodeError) as e:
            self.toasts.add_toast(Adw.Toast(title=f"Lettura non riuscita: {e}", timeout=3))

    def _su_salva(self, _action, _param) -> None:
        dialogo = Gtk.FileDialog(title="Salva il testo giustificato")
        dialogo.set_initial_name("testo-giustificato.txt")
        dialogo.save(self, None, self._salva_finito)

    def _salva_finito(self, dialogo: Gtk.FileDialog, risultato: Gio.AsyncResult) -> None:
        try:
            f = dialogo.save_finish(risultato)
        except GLib.Error:
            return
        avvio, fine = self.buffer_out.get_bounds()
        testo = self.buffer_out.get_text(avvio, fine, False)
        try:
            with open(f.get_path(), "w", encoding="utf-8") as fp:
                fp.write(testo)
            self.toasts.add_toast(Adw.Toast(title="File salvato", timeout=2))
        except OSError as e:
            self.toasts.add_toast(Adw.Toast(title=f"Salvataggio non riuscito: {e}", timeout=3))

    def _su_info(self, _action, _param) -> None:
        kwargs = dict(
            application_name="Lettera72",
            application_icon=APP_ID,
            version=VERSIONE,
            developer_name=AUTORE,
            license_type=Gtk.License.MIT_X11,
            website="https://github.com/braucci/Lettera72",
            comments=("Compositore di testo monospazio giustificato a colonna "
                      "fissa per email in testo semplice."),
            copyright=f"© 2026 {AUTORE}",
        )
        if hasattr(Adw, "AboutDialog"):
            Adw.AboutDialog(**kwargs).present(self)
        else:  # libadwaita < 1.5
            finestra = Adw.AboutWindow(**kwargs)
            finestra.set_transient_for(self)
            finestra.present()


class Lettera72(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID)

    def do_activate(self):
        win = self.props.active_window or FinestraLettera72(self)
        win.present()


def main() -> int:
    return Lettera72().run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
