import os, json, struct, sys, tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox
import customtkinter as ctk

try:
    import mw3 as mw
    HAS_MW3 = True
except ImportError:
    HAS_MW3 = False

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("blue")

LOADOUT_NAME_OFFSETS = {
    "npdata": {
        1: 0x4ACEB, 2: 0x4AE7C, 3: 0x4B00D, 4: 0x4B19E, 5: 0x4B32F,
        6: 0x4B4C0, 7: 0x4B651, 8: 0x4B7E2, 9: 0x4B973, 10: 0x4BB04,
        11: 0x4BC95, 12: 0x4BE26,
    },
    "mpdata": {
        1: 0x4BB57, 2: 0x4BCE8, 3: 0x4BE79, 4: 0x4C00A, 5: 0x4C19B,
        6: 0x4C32C, 7: 0x4C4BD, 8: 0x4C64E, 9: 0x4C7DF, 10: 0x4C970,
        11: 0x4CB01, 12: 0x4CC92,
    }
}

# ─── Path helpers ─────────────────────────────────────────────────────────────
def read_file(path):
    if path is None or not Path(path).is_file():
        return None
    with open(path, 'rb') as f:
        return f.read()

def write_file(data, path):
    if data is None or path is None:
        return
    with open(path, 'wb') as f:
        f.write(data)
    return True


def get_base_dir():
    if getattr(sys, 'frozen', False):
        return Path(sys.executable).parent
    return Path(__file__).parent


def prepare_members(members):
    for m in members:
        m["_search"] = (
            f"{m.get('name', '')} "
            f"{m.get('display_name', '')} "
            f"{m.get('value', '')}"
        ).lower()
    return members

# ─── Binary helpers ───────────────────────────────────────────────────────────

def read_str(data, offset, size):
    raw = data[offset:offset + size]
    null = raw.find(b"\x00")
    if null != -1:
        raw = raw[:null]
    return raw.decode("ascii", errors="ignore")

def write_str(data, offset, size, text):
    encoded = text.encode("ascii", errors="ignore")[:size]
    padded  = encoded.ljust(size, b"\x00")
    return data[:offset] + padded + data[offset + size:]

def read_u8(data, offset):
    return struct.unpack_from("<B", data, offset)[0]

def write_u8(data, offset, value):
    return data[:offset] + struct.pack("<B", value & 0xFF) + data[offset + 1:]

def read_u16(data, offset):
    return struct.unpack_from("<H", data, offset)[0]

def write_u16(data, offset, value):
    return data[:offset] + struct.pack("<H", value & 0xFFFF) + data[offset + 2:]

# ─── Loadout parsing ──────────────────────────────────────────────────────────

def parse_primary(data, base):
    atts = {}
    for i in range(5):
        off = base + (0x6B - 9 * i)
        atts[f"attachment_{i+1}"] = {"offset": off, "id": read_u16(data, off)}
    return {
        "loadout_name":    {"offset": base,          "value": read_str(data, base, 16),          "size": 16,   "type": "str"},
        "weapon_name":     {"offset": base + 0x32,   "value": read_str(data, base + 0x32, 0x14), "size": 0x14, "type": "str"},
        "weapon_id":       {"offset": base + 0x46,   "value": read_u8(data,  base + 0x46),                     "type": "u8"},
        "camo_id":         {"offset": base + 0x1F,   "value": read_u16(data, base + 0x1F),                     "type": "u16"},
        "gun_screen_id":   {"offset": base + 0x26,   "value": read_u16(data, base + 0x26),                     "type": "u16"},
        "charm_id":        {"offset": base + 0x28,   "value": read_u16(data, base + 0x28),                     "type": "u16"},
        "large_decal_id":  {"offset": base + 0x2A,   "value": read_u16(data, base + 0x2A),                     "type": "u16"},
        "sticker1_id":     {"offset": base + 0x2C,   "value": read_u16(data, base + 0x2C),                     "type": "u16"},
        "sticker2_id":     {"offset": base + 0x2E,   "value": read_u16(data, base + 0x2E),                     "type": "u16"},
        "sticker3_id":     {"offset": base + 0x30,   "value": read_u16(data, base + 0x30),                     "type": "u16"},
        "lethal_id":       {"offset": base + 0x170,  "value": read_u8(data,  base + 0x170),                    "type": "u8"},
        "tactical_id":     {"offset": base + 0x173,  "value": read_u8(data,  base + 0x173),                    "type": "u8"},
        "field_upgrade_id":{"offset": base + 0x18D,  "value": read_u8(data,  base + 0x18D),                    "type": "u8"},
        "gear_id":         {"offset": base + 0x17C,  "value": read_u8(data,  base + 0x17C),                    "type": "u8"},
        "gloves_id":       {"offset": base + 0x17D,  "value": read_u8(data,  base + 0x17D),                    "type": "u8"},
        "boots_id":        {"offset": base + 0x17E,  "value": read_u8(data,  base + 0x17E),                    "type": "u8"},
        "attachments":     atts,
    }

def parse_secondary(data, base):
    atts = {}
    for i in range(5):
        off = base + (0xDB - 9 * i)
        atts[f"attachment_{i+1}"] = {"offset": off, "id": read_u16(data, off)}
    return {
        "weapon_name":     {"offset": base + 0xA2,   "value": read_str(data, base + 0xA2, 0x14), "size": 0x14, "type": "str"},
        "weapon_id":       {"offset": base + 0xB6,   "value": read_u8(data,  base + 0xB6),                     "type": "u8"},
        "camo_id":         {"offset": base + 0x8F,   "value": read_u16(data, base + 0x8F),                     "type": "u16"},
        "gun_screen_id":   {"offset": base + 0x96,   "value": read_u16(data, base + 0x96),                     "type": "u16"},
        "charm_id":        {"offset": base + 0x98,   "value": read_u16(data, base + 0x98),                     "type": "u16"},
        "large_decal_id":  {"offset": base + 0x9A,   "value": read_u16(data, base + 0x9A),                     "type": "u16"},
        "sticker1_id":     {"offset": base + 0x9C,   "value": read_u16(data, base + 0x9C),                     "type": "u16"},
        "sticker2_id":     {"offset": base + 0x9E,   "value": read_u16(data, base + 0x9E),                     "type": "u16"},
        "sticker3_id":     {"offset": base + 0xA0,   "value": read_u16(data, base + 0xA0),                     "type": "u16"},
        "attachments":     atts,
    }

# ─── JSON lookup helpers ──────────────────────────────────────────────────────

def build_lookup(members):
    return {m["value"]: m for m in members}

def member_label(m):
    if not m:
        return None
    dn = m.get("display_name", "")
    n  = m.get("name", "")
    v  = m.get("value", "?")
    if dn and dn != n:
        return f"{n} / {dn}  (id {v})"
    return f"{n}  (id {v})"

def search_members(members, query):
    q = query.lower()
    return [m for m in members if q in m["_search"]]

# ─── Searchable dropdown ──────────────────────────────────────────────────────

class SearchableDropdown(ctk.CTkToplevel):
    def __init__(self, parent, members, current_id, on_select, title="Select"):
        super().__init__(parent)

        self.title(title)
        self.geometry("700x500")
        self.grab_set()

        self.members = members
        self.filtered = members
        self.on_select = on_select

        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", self._refresh)

        top = ctk.CTkFrame(self)
        top.pack(fill="x", padx=10, pady=10)

        ctk.CTkLabel(top, text="Search:").pack(side="left")

        search_entry = ctk.CTkEntry(
            top,
            textvariable=self.search_var,
            width=500
        )
        search_entry.pack(side="left", padx=10, fill="x", expand=True)

        frame = tk.Frame(self)
        frame.pack(fill="both", expand=True, padx=10, pady=(0, 10))

        scrollbar = tk.Scrollbar(frame)
        scrollbar.pack(side="right", fill="y")

        self.listbox = tk.Listbox(
            frame,
            yscrollcommand=scrollbar.set,
            font=("Consolas", 10)
        )

        self.listbox.pack(fill="both", expand=True)
        scrollbar.config(command=self.listbox.yview)

        self.listbox.bind("<Double-Button-1>", self._pick_selected)
        self.listbox.bind("<Return>", self._pick_selected)

        self.index_to_member = []

        self._refresh()

        self.after(50, search_entry.focus_set)

    def _refresh(self, *_):
        query = self.search_var.get().strip()

        if query:
            self.filtered = search_members(self.members, query)
        else:
            self.filtered = self.members

        self.listbox.delete(0, tk.END)
        self.index_to_member.clear()

        for m in self.filtered:
            dn = m.get("display_name", "")
            n = m.get("name", "")
            v = m.get("value", "?")

            if dn and dn != n:
                text = f"{v:5} | {n} / {dn}"
            else:
                text = f"{v:5} | {n}"

            self.listbox.insert(tk.END, text)
            self.index_to_member.append(m)

    def _pick_selected(self, event=None):
        sel = self.listbox.curselection()

        if not sel:
            return

        m = self.index_to_member[sel[0]]

        self.on_select(m)
        self.destroy()

# ─── Field row widget ─────────────────────────────────────────────────────────

class FieldRow(ctk.CTkFrame):
    def __init__(self, parent, label, field_key, current_value,
                 members=None, lookup=None, is_str=False, on_change=None, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.field_key = field_key
        self.members   = members or []
        self.lookup    = lookup or {}
        self.is_str    = is_str
        self.on_change = on_change
        self._current  = current_value

        self.columnconfigure(1, weight=0)
        self.columnconfigure(3, weight=1)

        ctk.CTkLabel(self, text=label, width=130, anchor="w",
                     font=ctk.CTkFont(size=12)).grid(row=0, column=0, padx=(0, 8), sticky="w")

        self.id_var = tk.StringVar(value=str(current_value))
        entry_width = 70

        if field_key == "loadout_name":
            entry_width = 300
        elif field_key == "weapon_name":
            entry_width = 250

        self.id_entry = ctk.CTkEntry(
            self,
            textvariable=self.id_var,
            width=entry_width,
            font=ctk.CTkFont(size=12)
        )
        self.id_entry.grid(row=0, column=1, padx=(0, 8))
        self.id_entry.bind("<FocusOut>", self._on_id_change)
        self.id_entry.bind("<Return>",   self._on_id_change)

        self.name_label = ctk.CTkLabel(self, text=self._resolve_name(current_value),
                                       anchor="w", font=ctk.CTkFont(size=11),
                                       text_color="#aaaaaa")
        self.name_label.grid(row=0, column=2, padx=(0, 8), sticky="w")

        if members and not is_str:
            ctk.CTkButton(self, text="⋯", width=32, height=28,
                          command=self._open_picker,
                          font=ctk.CTkFont(size=14)).grid(row=0, column=3, sticky="e")

    def _resolve_name(self, value):
        if self.is_str:
            return ""
        m = self.lookup.get(int(value) if str(value).isdigit() else value)
        if not m:
            return "Unknown"
        n  = m.get("name", "")
        dn = m.get("display_name", "")
        if dn and dn != n:
            return f"{n} / {dn}"
        return n

    def _on_id_change(self, _event=None):
        raw = self.id_var.get()
        if self.is_str:
            self._current = raw
            if self.on_change:
                self.on_change(self.field_key, raw)
            return
        try:
            v = int(raw)
        except ValueError:
            self.id_var.set(str(self._current))
            return
        self._current = v
        self.name_label.configure(text=self._resolve_name(v))
        if self.on_change:
            self.on_change(self.field_key, v)

    def _open_picker(self):
        SearchableDropdown(
            self.winfo_toplevel(), self.members, self._current,
            on_select=self._from_picker,
            title=self.field_key.replace("_", " ").title()
        )

    def _from_picker(self, m):
        v = m["value"]
        self._current = v
        self.id_var.set(str(v))
        self.name_label.configure(text=self._resolve_name(v))
        if self.on_change:
            self.on_change(self.field_key, v)

    def set_value(self, value):
        self._current = value
        self.id_var.set(str(value))
        if not self.is_str:
            self.name_label.configure(text=self._resolve_name(value))

# ─── Section frame ────────────────────────────────────────────────────────────

class SectionFrame(ctk.CTkFrame):
    def __init__(self, parent, title, **kwargs):
        super().__init__(parent, **kwargs)
        ctk.CTkLabel(self, text=title,
                     font=ctk.CTkFont(size=13, weight="bold"),
                     text_color="#5b9bd5").pack(anchor="w", padx=10, pady=(8, 2))
        ctk.CTkFrame(self, height=1, fg_color="#3a3a3a").pack(fill="x", padx=10, pady=(0, 6))
        self.body = ctk.CTkFrame(self, fg_color="transparent")
        self.body.pack(fill="x", padx=10, pady=(0, 8))

# ─── Weapon panel ─────────────────────────────────────────────────────────────

class WeaponPanel(ctk.CTkFrame):
    def __init__(self, parent, title, weapon_data, lookups, is_primary, on_change, **kwargs):
        super().__init__(parent, **kwargs)
        self.is_primary = is_primary
        self.on_change  = on_change
        self.rows       = {}

        ctk.CTkLabel(self, text=title,
                     font=ctk.CTkFont(size=15, weight="bold"),
                     text_color="#e0e0e0").pack(anchor="w", padx=12, pady=(10, 4))

        # Weapon identity
        sec = SectionFrame(self, "Weapon")
        sec.pack(fill="x", padx=8, pady=4)

        if is_primary:
            self._add_row(sec.body, "Loadout Name", "loadout_name",
                          weapon_data["loadout_name"]["value"], is_str=True)

        self._add_row(sec.body, "Weapon Name", "weapon_name",
                      weapon_data["weapon_name"]["value"], is_str=True)
        self._add_row(sec.body, "Weapon ID", "weapon_id",
                      weapon_data["weapon_id"]["value"],
                      members=lookups["weapon_members"], lookup=lookups["weapon"])
        self._add_row(sec.body, "Camo ID", "camo_id",
                      weapon_data["camo_id"]["value"],
                      members=lookups["camo_members"], lookup=lookups["camo"])

        # Attachments
        sec2 = SectionFrame(self, "Attachments")
        sec2.pack(fill="x", padx=8, pady=4)
        for k, att in weapon_data["attachments"].items():
            self._add_row(sec2.body, k.replace("_", " ").title(), f"att_{k}",
                          att["id"],
                          members=lookups["attachment_members"],
                          lookup=lookups["attachment"])

        # Cosmetics
        sec3 = SectionFrame(self, "Cosmetics")
        sec3.pack(fill="x", padx=8, pady=4)
        for label, key, mems, lkp in [
            ("Gun Screen",  "gun_screen_id",  lookups["cosmetic_members"],  lookups["cosmetic"]),
            ("Charm",       "charm_id",        lookups["cosmetic_members"],  lookups["cosmetic"]),
            ("Large Decal", "large_decal_id",  lookups["cosmetic_members"],  lookups["cosmetic"]),
            ("Sticker 1",   "sticker1_id",     lookups["sticker_members"],   lookups["sticker"]),
            ("Sticker 2",   "sticker2_id",     lookups["sticker_members"],   lookups["sticker"]),
            ("Sticker 3",   "sticker3_id",     lookups["sticker_members"],   lookups["sticker"]),
        ]:
            self._add_row(sec3.body, label, key, weapon_data[key]["value"],
                          members=mems, lookup=lkp)

        # Equipment (primary only)
        if is_primary:
            sec4 = SectionFrame(self, "Equipment  (IDs only)")
            sec4.pack(fill="x", padx=8, pady=4)
            for label, key in [
                ("Lethal",        "lethal_id"),
                ("Tactical",      "tactical_id"),
                ("Field Upgrade", "field_upgrade_id"),
                ("Gear",          "gear_id"),
                ("Gloves",        "gloves_id"),
                ("Boots",         "boots_id"),
            ]:
                self._add_row(sec4.body, label, key, weapon_data[key]["value"])

    def _add_row(self, parent, label, key, value, members=None, lookup=None, is_str=False):
        row = FieldRow(parent, label, key, value, members=members, lookup=lookup,
                       is_str=is_str, on_change=self.on_change)
        row.pack(fill="x", pady=2)
        self.rows[key] = row

    def reload(self, weapon_data):
        for key, row in self.rows.items():
            if key.startswith("att_"):
                att_key = key[4:]
                if att_key in weapon_data.get("attachments", {}):
                    row.set_value(weapon_data["attachments"][att_key]["id"])
            elif key in weapon_data:
                entry = weapon_data[key]
                row.set_value(entry.get("value", entry.get("id", 0)))

# ─── Loadout tab (lazy-built) ─────────────────────────────────────────────────

class LoadoutTab(ctk.CTkFrame):
    """Content is built the first time this tab is shown (lazy)."""

    def __init__(self, parent, loadout_num, app, **kwargs):
        super().__init__(parent, **kwargs)
        self.loadout_num = loadout_num
        self.app         = app
        self._built      = False

        # Placeholder shown before first render
        self._placeholder = ctk.CTkLabel(
            self, text="Loading…", font=ctk.CTkFont(size=13), text_color="#555566"
        )
        self._placeholder.place(relx=0.5, rely=0.5, anchor="center")

    def ensure_built(self):
        """Parse & build UI on first visit."""
        if self._built:
            return
        self._built = True
        self._placeholder.destroy()

        base = LOADOUT_NAME_OFFSETS[self.app.file_name][self.loadout_num]
        self.primary_data   = parse_primary(self.app.data, base)
        self.secondary_data = parse_secondary(self.app.data, base)
        lookups = self.app.lookups

        scroll = ctk.CTkScrollableFrame(self)
        scroll.pack(fill="both", expand=True)

        col = ctk.CTkFrame(scroll, fg_color="transparent")
        col.pack(fill="both", expand=True, padx=6, pady=6)
        col.columnconfigure(0, weight=1, uniform="col")
        col.columnconfigure(1, weight=1, uniform="col")

        self.primary_panel = WeaponPanel(
            col, "⬡  PRIMARY", self.primary_data, lookups,
            is_primary=True, on_change=self._on_primary_change,
            corner_radius=10, border_width=1, border_color="#3a5a7a"
        )
        self.primary_panel.grid(row=0, column=0, padx=(0, 4), sticky="nsew")

        self.secondary_panel = WeaponPanel(
            col, "⬡  SECONDARY", self.secondary_data, lookups,
            is_primary=False, on_change=self._on_secondary_change,
            corner_radius=10, border_width=1, border_color="#3a5a7a"
        )
        self.secondary_panel.grid(row=0, column=1, padx=(4, 0), sticky="nsew")

    def _on_primary_change(self, field_key, value):
        d = self.primary_data
        if field_key == "loadout_name":
            self.app.data = write_str(self.app.data, d["loadout_name"]["offset"], d["loadout_name"]["size"], value)
            d["loadout_name"]["value"] = value
            self.app.update_tab_name(self.loadout_num, value)
        elif field_key == "weapon_name":
            self.app.data = write_str(self.app.data, d["weapon_name"]["offset"], d["weapon_name"]["size"], value)
            d["weapon_name"]["value"] = value
        elif field_key == "weapon_id":
            self.app.data = write_u8(self.app.data, d["weapon_id"]["offset"], value)
            d["weapon_id"]["value"] = value
        elif field_key == "camo_id":
            self.app.data = write_u16(self.app.data, d["camo_id"]["offset"], value)
            d["camo_id"]["value"] = value
        elif field_key.startswith("att_attachment_"):
            att_key = "attachment_" + field_key.replace("att_attachment_", "")
            if att_key in d["attachments"]:
                self.app.data = write_u16(self.app.data, d["attachments"][att_key]["offset"], value)
                d["attachments"][att_key]["id"] = value
        elif field_key in ("gun_screen_id","charm_id","large_decal_id",
                           "sticker1_id","sticker2_id","sticker3_id"):
            self.app.data = write_u16(self.app.data, d[field_key]["offset"], value)
            d[field_key]["value"] = value
        elif field_key in ("lethal_id","tactical_id","field_upgrade_id",
                           "gear_id","gloves_id","boots_id"):
            self.app.data = write_u8(self.app.data, d[field_key]["offset"], value)
            d[field_key]["value"] = value
        self.app.mark_dirty()

    def _on_secondary_change(self, field_key, value):
        d = self.secondary_data
        if field_key == "weapon_name":
            self.app.data = write_str(self.app.data, d["weapon_name"]["offset"], d["weapon_name"]["size"], value)
            d["weapon_name"]["value"] = value
        elif field_key == "weapon_id":
            self.app.data = write_u8(self.app.data, d["weapon_id"]["offset"], value)
            d["weapon_id"]["value"] = value
        elif field_key == "camo_id":
            self.app.data = write_u16(self.app.data, d["camo_id"]["offset"], value)
            d["camo_id"]["value"] = value
        elif field_key.startswith("att_attachment_"):
            att_key = "attachment_" + field_key.replace("att_attachment_", "")
            if att_key in d["attachments"]:
                self.app.data = write_u16(self.app.data, d["attachments"][att_key]["offset"], value)
                d["attachments"][att_key]["id"] = value
        elif field_key in ("gun_screen_id","charm_id","large_decal_id",
                           "sticker1_id","sticker2_id","sticker3_id"):
            self.app.data = write_u16(self.app.data, d[field_key]["offset"], value)
            d[field_key]["value"] = value
        self.app.mark_dirty()

# ─── Main application ──────────────────────────────────────────────────────────

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("MW3 Save Editor")
        self.geometry("1280x820")
        self.minsize(900, 600)

        self.data          = None
        self.file_path     = None
        self.file_name     = None
        self.lookups       = None
        self.loadouts_json = None
        self._dirty        = False
        self.tab_widgets   = {}   # {n: (label, LoadoutTab)}
        self._mode         = None # "mp" or "np" (for repack)

        self._build_toolbar()
        self._build_main_area()
        self._ensure_lookups()   # try auto-load JSON on startup

    # ── Toolbar ───────────────────────────────────────────────────────────────

    def _build_toolbar(self):
        bar = ctk.CTkFrame(self, height=52, corner_radius=0, fg_color="#1a1a2e")
        bar.pack(fill="x", side="top")
        bar.pack_propagate(False)

        ctk.CTkLabel(bar, text="MW3 Save Editor by Alfazari911",
                     font=ctk.CTkFont(size=16, weight="bold"),
                     text_color="#5b9bd5").pack(side="left", padx=18)

        self.save_btn = ctk.CTkButton(bar, text="💾  Save File", width=120,
                                      command=self._save_file,
                                      fg_color="#1f4e79", hover_color="#2e6faa",
                                      state="disabled")
        self.save_btn.pack(side="right", padx=8, pady=8)

        ctk.CTkButton(bar, text="📂  Open Save File", width=120,
                      command=self._open_bin,
                      fg_color="#1f4e79", hover_color="#2e6faa").pack(side="right", padx=4, pady=8)

        self.status_label = ctk.CTkLabel(bar, text="No file loaded",
                                         font=ctk.CTkFont(size=11),
                                         text_color="#888888")
        self.status_label.pack(side="right", padx=12)

    # ── Main area ─────────────────────────────────────────────────────────────

    def _build_main_area(self):
        self.main_frame = ctk.CTkFrame(self, fg_color="#111122", corner_radius=0)
        self.main_frame.pack(fill="both", expand=True)

        self.placeholder = ctk.CTkLabel(
            self.main_frame,
            text="If Someone Sold You This Tool, Then You Got Scammed.",
            font=ctk.CTkFont(size=13), text_color="#555566"
        )
        self.placeholder.place(relx=0.5, rely=0.5, anchor="center")
        self.tabview = None

    # ── Lazy tab building ─────────────────────────────────────────────────────

    def _build_tabs(self):
        if self.tabview:
            self.tabview.destroy()

        self.tabview = ctk.CTkTabview(
            self.main_frame, fg_color="#111122",
            segmented_button_fg_color="#1a1a2e",
            segmented_button_selected_color="#1f4e79",
            segmented_button_unselected_color="#1a1a2e",
            segmented_button_selected_hover_color="#2e6faa",
            command=self._on_tab_switch   # fires when tab changes
        )
        self.tabview.pack(fill="both", expand=True, padx=6, pady=6)

        self.tab_widgets = {}
        for n in range(1, 13):
            base   = LOADOUT_NAME_OFFSETS[self.file_name][n]
            lname  = read_str(self.data, base, 16) or f"Loadout {n}"
            label  = f"{n}: {lname}"
            self.tabview.add(label)
            lt = LoadoutTab(self.tabview.tab(label), n, self)
            lt.pack(fill="both", expand=True)
            self.tab_widgets[n] = (label, lt)

        # Build the first tab immediately so the user sees content right away
        self._build_current_tab()

    def _on_tab_switch(self):
        self._build_current_tab()

    def _build_current_tab(self):
        current = self.tabview.get()
        for n, (label, lt) in self.tab_widgets.items():
            if label == current:
                lt.ensure_built()
                break

    # ── Auto-load JSON ────────────────────────────────────────────────────────

    def _find_json_auto(self, bin_path=None):
        """Search common locations for loadouts.json and load it silently."""
        candidates = []

        # 1. Next to the opened .bin file
        if bin_path:
            candidates.append(Path(bin_path).parent / "loadouts.json")

        # 2. Next to this script / executable
        candidates.append(get_base_dir() / "loadouts.json")

        # 3. Current working directory
        candidates.append(Path.cwd() / "loadouts.json")

        for p in candidates:
            if p.is_file():
                try:
                    with open(p, "r", encoding="utf-8") as f:
                        self.loadouts_json = json.load(f)
                    return str(p)
                except Exception:
                    pass
        return None

    def _ensure_lookups(self, bin_path=None):
        # Try auto-discover if we don't have JSON yet
        if not self.loadouts_json:
            found = self._find_json_auto(bin_path)
            if found:
                suffix = f"  ✓ JSON (auto: {Path(found).name})"
                current = self.status_label.cget("text")
                # Avoid duplicating the suffix
                if "✓ JSON" not in current:
                    self.status_label.configure(
                        text=current + suffix, text_color="#aaaaaa"
                    )

        empty = []
        empty_lk = {}
        if not self.loadouts_json:
            self.lookups = {
                "weapon":             empty_lk, "weapon_members":     empty,
                "camo":               empty_lk, "camo_members":       empty,
                "attachment":         empty_lk, "attachment_members": empty,
                "cosmetic":           empty_lk, "cosmetic_members":   empty,
                "sticker":            empty_lk, "sticker_members":    empty,
            }
            return

        enums = self.loadouts_json.get("enums", {})

        def get_enum(key):
            members = enums.get(key, {}).get("members", [])
            prepare_members(members)
            return members, build_lookup(members)

        wm, wl     = get_enum("LoadoutWeapon")
        cm, cl     = get_enum("Camouflage")
        am, al     = get_enum("Attachment")
        cosm, cosl = get_enum("CosmeticAttachment")
        stm, stl   = get_enum("Sticker")

        self.lookups = {
            "weapon":             wl, "weapon_members":     wm,
            "camo":               cl, "camo_members":       cm,
            "attachment":         al, "attachment_members": am,
            "cosmetic":           cosl,"cosmetic_members":  cosm,
            "sticker":            stl, "sticker_members":   stm,
        }

    # ── File ops ──────────────────────────────────────────────────────────────

    def _open_bin(self):
        


        mw.do_unpack()
        output_dir = get_base_dir() / "unpacked"

        #if mpdata_decompressed.bin exists, we always use that rather than npdata_decompressed.bin


        mp_decompressed_data=read_file(output_dir/'mpdata_decompressed.bin')

        if not mp_decompressed_data:
    
            np_decompressed_data=read_file(output_dir/'npdata_decompressed.bin')

            if not np_decompressed_data:
                print('Could not find any files')
                return
            
            print('Could not find mpdata, opening npdata instead')
            self.data=np_decompressed_data
            self.file_name = "npdata"
            self._mode = "np"
            file_path=output_dir/'npdata_decompressed.bin'

        else:
            self._mode = "mp"
            self.file_name = "mpdata"
            self.data=mp_decompressed_data
            file_path=output_dir/'mpdata_decompressed.bin'


        self._ensure_lookups(bin_path=file_path)

        self.placeholder.place_forget()
        self._build_tabs()
        self.status_label.configure(
            text=f"{Path(file_path).name}  [{self.file_name}]", text_color="#aaaaaa"
        )
        self._dirty = False
        self.save_btn.configure(state="normal")


    def _save_file(self):
        self.focus_force()
        self.update()

        if self.data is None:
            return

        # Write decompressed bin then repack if mw3 is available
        if HAS_MW3:
            output_dir = get_base_dir() / "unpacked"
            output_dir.mkdir(exist_ok=True)
            fname = "mpdata_decompressed.bin" if self._mode == "mp" else "npdata_decompressed.bin"
            out_path = output_dir / fname
            with open(out_path, "wb") as f:
                f.write(self.data)
            try:
                mw.do_repack()
                self._dirty = False
                self.title("MW3 Save Editor")
                messagebox.showinfo("Saved", f"Repacked successfully.\nDecompressed bin: {out_path}")
            except Exception as e:
                messagebox.showerror("Repack error", str(e))
    # ── Helpers ───────────────────────────────────────────────────────────────

    def mark_dirty(self):
        if not self._dirty:
            self._dirty = True
            self.title("MW3 Save Editor  ● ")

    def update_tab_name(self, loadout_num, new_name):
        if loadout_num not in self.tab_widgets:
            return
        old_label, lt = self.tab_widgets[loadout_num]
        new_label = f"{loadout_num}: {new_name}" if new_name else f"Loadout {loadout_num}"
        try:
            self.tabview.rename(old_label, new_label)
        except Exception:
            pass
        self.tab_widgets[loadout_num] = (new_label, lt)


if __name__ == "__main__":



    app = App()
    app.mainloop()