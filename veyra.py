import json
import re
import sys
import urllib.request
from pathlib import Path

from PySide6.QtCore import Qt, QThread, QTimer, Signal
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QDialog, QDialogButtonBox, QFormLayout, QFrame,
    QHBoxLayout, QLabel, QLineEdit, QListWidget, QMainWindow, QMessageBox,
    QPlainTextEdit, QPushButton, QScrollArea, QSizeGrip, QSpinBox, QTextEdit,
    QVBoxLayout, QWidget,
)

CHAT_FILE = Path.home() / ".veyra_chats.json"
SETTINGS_FILE = Path.home() / ".veyra_settings.json"

DEFAULT_SYSTEM = (
    "You are Veyra, a helpful assistant and a skilled programmer. "
    "When the user asks for code or a script, always write the COMPLETE, working script "
    "inside one code block, with the language name after the backticks (for example ```python). "
    "Never use placeholders like '...' or 'your code here'. "
    "Keep any explanation short, before or after the code block. "
    "Remember what the user said earlier."
)
DEFAULTS = {
    "model": "qwen3.5:2b",
    "url": "http://localhost:11434/api/chat",
    "memory": 8,
    "think": False,
    "system": DEFAULT_SYSTEM,
}

# Palette
VIOLET = "#7C3AED"
CYAN = "#06B6D4"
DEEP_INK = "#0B1020"
SURFACE = "#121A2E"
CHROME = "#0E1526"
BORDER = "#1E2A47"
SOFT = "#1B2540"
SOFT_HOVER = "#26335A"
TEXT = "#E5E7EB"
MUTED = "#6B7280"
SUCCESS = "#22C55E"
WARNING = "#F59E0B"
DANGER = "#EF4444"

# Code blocks: black background, green text
CODE_BG = "#000000"
CODE_TEXT = "#22FF55"
CODE_BORDER = "#14351C"
CODE_BUTTON = "#0F2A17"
CODE_BUTTON_HOVER = "#1F5A2C"

STYLE = f"""
QMainWindow {{ background: {DEEP_INK}; }}
QWidget#root {{ background: {DEEP_INK}; border: 1px solid {BORDER}; }}
QWidget#titlebar {{ background: {CHROME}; border-bottom: 1px solid {BORDER}; }}
QDialog {{ background: {SURFACE}; }}
QLabel {{ color: {TEXT}; font-size: 14px; }}
QLabel#title {{ font-size: 20px; font-weight: 700; }}
QLabel#muted {{ color: {MUTED}; font-size: 11px; font-weight: 700; }}
QLabel#status {{ color: {MUTED}; font-size: 12px; }}
QFrame#panel {{ background: {SURFACE}; border-radius: 16px; }}

QPushButton#winbtn {{
    background: transparent; color: {MUTED}; border: none; font-size: 14px;
}}
QPushButton#winbtn:hover {{ background: {SOFT_HOVER}; color: {TEXT}; }}
QPushButton#winclose {{
    background: transparent; color: {MUTED}; border: none; font-size: 14px;
}}
QPushButton#winclose:hover {{ background: {DANGER}; color: white; }}

QPushButton#primary {{
    background: {VIOLET}; color: white; border: none; border-radius: 10px;
    padding: 10px 18px; font-size: 14px; font-weight: 600;
}}
QPushButton#primary:hover {{ background: {CYAN}; }}
QPushButton#primary:disabled {{ background: {SOFT}; color: {MUTED}; }}

QPushButton#ghost {{
    background: {SOFT}; color: {TEXT}; border: none; border-radius: 10px;
    padding: 10px; font-size: 13px;
}}
QPushButton#ghost:hover {{ background: {SOFT_HOVER}; }}

QPushButton#danger {{
    background: transparent; color: {DANGER}; border: 1px solid {DANGER};
    border-radius: 10px; padding: 10px; font-size: 13px;
}}
QPushButton#danger:hover {{ background: {DANGER}; color: white; }}

QListWidget {{ background: transparent; border: none; outline: none; font-size: 14px; }}
QListWidget::item {{ color: {TEXT}; padding: 10px 12px; border-radius: 10px; margin: 2px 0; }}
QListWidget::item:hover {{ background: {SOFT}; }}
QListWidget::item:selected {{ background: {VIOLET}; color: white; }}

QLineEdit, QTextEdit, QSpinBox {{
    background: {SOFT}; color: {TEXT}; border: 1px solid {SOFT};
    border-radius: 10px; padding: 8px 10px; font-size: 13px;
}}
QLineEdit:focus, QTextEdit:focus, QSpinBox:focus {{ border: 1px solid {CYAN}; }}
QLineEdit#input {{ border-radius: 12px; padding: 11px 14px; font-size: 14px; }}

QCheckBox {{ color: {TEXT}; font-size: 13px; spacing: 8px; }}
QCheckBox::indicator {{ width: 16px; height: 16px; border-radius: 4px; background: {SOFT}; }}
QCheckBox::indicator:checked {{ background: {VIOLET}; }}

QFrame#codeblock {{
    background: {CODE_BG}; border: 1px solid {CODE_BORDER}; border-radius: 10px;
}}
QLabel#codelang {{
    background: transparent; color: {CODE_TEXT}; font-size: 11px; font-weight: 700;
}}
QPushButton#copy {{
    background: {CODE_BUTTON}; color: {CODE_TEXT}; border: 1px solid {CODE_BORDER};
    border-radius: 6px; padding: 4px 12px; font-size: 12px;
}}
QPushButton#copy:hover {{ background: {CODE_BUTTON_HOVER}; }}
QPlainTextEdit#codetext {{
    background: {CODE_BG}; color: {CODE_TEXT}; border: none;
    selection-background-color: #14532D; padding: 6px 12px;
}}

QScrollArea {{ background: transparent; border: none; }}
QWidget#qt_scrollarea_viewport {{ background: transparent; }}
QWidget#chatbody {{ background: transparent; }}
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 4px; }}
QScrollBar::handle:vertical {{ background: {SOFT}; border-radius: 5px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: {SOFT_HOVER}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
"""

FENCE = re.compile(r"```[ \t]*([\w+.-]*)[ \t]*\n(.*?)```", re.S)


def load_settings():
    settings = dict(DEFAULTS)
    try:
        settings.update(json.loads(SETTINGS_FILE.read_text()))
    except (OSError, ValueError):
        pass
    return settings


def save_settings(settings):
    SETTINGS_FILE.write_text(json.dumps(settings, ensure_ascii=False, indent=1))


def split_blocks(text):
    """Splits a reply into ("text", "", content) and ("code", language, content) parts."""
    if text.count("```") % 2 == 1:  # reply was cut off inside a code block
        text += "\n```"
    parts = []
    pos = 0
    for m in FENCE.finditer(text):
        if m.start() > pos:
            parts.append(("text", "", text[pos:m.start()].strip()))
        parts.append(("code", m.group(1) or "code", m.group(2).rstrip("\n")))
        pos = m.end()
    tail = text[pos:].strip()
    if tail:
        parts.append(("text", "", tail))
    return [p for p in parts if p[2]]


class AskWorker(QThread):
    """Talks to Ollama in the background so the window doesn't freeze."""
    done = Signal(object, str)

    def __init__(self, chat, history, settings):
        super().__init__()
        self.chat = chat
        self.history = history
        self.settings = settings

    def run(self):
        try:
            body = json.dumps({
                "model": self.settings["model"],
                "messages": self.history,
                "stream": False,
                "think": bool(self.settings["think"]),
                "options": {"num_predict": 4096},  # room for full scripts
            }).encode()
            req = urllib.request.Request(
                self.settings["url"], data=body,
                headers={"Content-Type": "application/json"}
            )
            with urllib.request.urlopen(req, timeout=600) as r:
                reply = json.loads(r.read())["message"]["content"]
            reply = re.sub(r"<think>.*?</think>", "", reply, flags=re.S).strip()
        except Exception as e:
            reply = f"Error talking to Ollama: {e}"
        self.done.emit(self.chat, reply)


class TitleBar(QWidget):
    """Custom window bar: logo, title, and minimize / maximize / close buttons."""

    def __init__(self, window):
        super().__init__()
        self.win = window
        self.setObjectName("titlebar")
        self.setFixedHeight(44)

        row = QHBoxLayout(self)
        row.setContentsMargins(14, 0, 0, 0)
        row.setSpacing(10)

        logo = QLabel("V")
        logo.setFixedSize(24, 24)
        logo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        logo.setStyleSheet(
            f"background: qlineargradient(x1:0, y1:0, x2:1, y2:1, "
            f"stop:0 {VIOLET}, stop:1 {CYAN}); color: white; "
            f"border-radius: 6px; font-size: 12px; font-weight: 800;"
        )
        title = QLabel("Veyra")
        title.setStyleSheet(f"color: {TEXT}; font-size: 13px; font-weight: 600;")
        row.addWidget(logo)
        row.addWidget(title)
        row.addStretch()

        self.min_btn = self.chrome_button("–", "winbtn")
        self.max_btn = self.chrome_button("□", "winbtn")
        self.close_btn = self.chrome_button("✕", "winclose")
        self.min_btn.setToolTip("Minimize")
        self.max_btn.setToolTip("Maximize")
        self.close_btn.setToolTip("Close")
        self.min_btn.clicked.connect(self.win.showMinimized)
        self.max_btn.clicked.connect(self.toggle_max)
        self.close_btn.clicked.connect(self.win.close)
        for b in (self.min_btn, self.max_btn, self.close_btn):
            row.addWidget(b)

    def chrome_button(self, text, name):
        b = QPushButton(text)
        b.setObjectName(name)
        b.setFixedSize(46, 44)
        b.setCursor(Qt.CursorShape.PointingHandCursor)
        return b

    def toggle_max(self):
        if self.win.isMaximized():
            self.win.showNormal()
        else:
            self.win.showMaximized()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            handle = self.win.windowHandle()
            if handle:
                handle.startSystemMove()  # lets the window manager drag the window
        super().mousePressEvent(event)

    def mouseDoubleClickEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.toggle_max()


class SettingsDialog(QDialog):
    def __init__(self, parent, settings):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.setMinimumWidth(480)

        self.model = QLineEdit()
        self.memory = QSpinBox()
        self.memory.setRange(1, 30)
        self.think = QCheckBox("Let the model think before answering (slower)")
        self.system = QTextEdit()
        self.system.setFixedHeight(130)
        self.url = QLineEdit()
        self.fill(settings)

        form = QFormLayout()
        form.setSpacing(12)
        form.addRow("Model", self.model)
        form.addRow("Memory (messages)", self.memory)
        form.addRow("", self.think)
        form.addRow("Personality", self.system)
        form.addRow("Ollama URL", self.url)

        reset_btn = QPushButton("Reset defaults")
        reset_btn.setObjectName("ghost")
        reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        reset_btn.clicked.connect(lambda: self.fill(DEFAULTS))

        clear_btn = QPushButton("Delete all chats")
        clear_btn.setObjectName("danger")
        clear_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        clear_btn.clicked.connect(self.confirm_clear)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setObjectName("primary")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)

        bottom = QHBoxLayout()
        bottom.addWidget(reset_btn)
        bottom.addWidget(clear_btn)
        bottom.addStretch()
        bottom.addWidget(buttons)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(16)
        title = QLabel("Settings")
        title.setObjectName("title")
        layout.addWidget(title)
        layout.addLayout(form)
        layout.addSpacing(8)
        layout.addLayout(bottom)

    def fill(self, s):
        self.model.setText(s["model"])
        self.memory.setValue(int(s["memory"]))
        self.think.setChecked(bool(s["think"]))
        self.system.setPlainText(s["system"])
        self.url.setText(s["url"])

    def values(self):
        return {
            "model": self.model.text().strip() or DEFAULTS["model"],
            "url": self.url.text().strip() or DEFAULTS["url"],
            "memory": self.memory.value(),
            "think": self.think.isChecked(),
            "system": self.system.toPlainText().strip() or DEFAULT_SYSTEM,
        }

    def confirm_clear(self):
        answer = QMessageBox.question(
            self, "Delete all chats",
            "Delete every chat? This can't be undone.",
        )
        if answer == QMessageBox.StandardButton.Yes:
            self.parent().clear_all_chats()
            self.reject()


class CodeBlock(QFrame):
    """A black code box with green text and a Copy button."""

    def __init__(self, lang, code):
        super().__init__()
        self.setObjectName("codeblock")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        head = QHBoxLayout()
        head.setContentsMargins(12, 6, 8, 6)
        label = QLabel(lang)
        label.setObjectName("codelang")
        self.copy_btn = QPushButton("Copy")
        self.copy_btn.setObjectName("copy")
        self.copy_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.copy_btn.clicked.connect(lambda: self.copy(code))
        head.addWidget(label)
        head.addStretch()
        head.addWidget(self.copy_btn)
        layout.addLayout(head)

        edit = QPlainTextEdit(code)
        edit.setObjectName("codetext")
        edit.setReadOnly(True)
        edit.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        font = QFont("Monospace")
        font.setStyleHint(QFont.StyleHint.Monospace)
        font.setPointSize(11)
        edit.setFont(font)
        lines = code.count("\n") + 1
        edit.setFixedHeight(min(max(lines * 19 + 16, 70), 480))
        layout.addWidget(edit)

    def copy(self, code):
        QApplication.clipboard().setText(code)
        self.copy_btn.setText("Copied!")
        timer = QTimer(self)  # owned by this block, so it stops if the block is deleted
        timer.setSingleShot(True)
        timer.timeout.connect(lambda: self.copy_btn.setText("Copy"))
        timer.start(1500)


class MessageRow(QWidget):
    """One chat message. Text goes in rounded bubbles, code goes in green-on-black boxes."""

    def __init__(self, role, text):
        super().__init__()
        user = role == "user"

        col = QVBoxLayout(self)
        col.setContentsMargins(0, 6, 0, 6)
        col.setSpacing(4)

        name = QLabel("You" if user else "Veyra")
        name.setStyleSheet(
            f"color: {MUTED if user else CYAN}; font-size: 11px; font-weight: 700;"
        )
        col.addWidget(name, alignment=Qt.AlignmentFlag.AlignRight if user
                      else Qt.AlignmentFlag.AlignLeft)

        for kind, lang, content in split_blocks(text):
            if kind == "code":
                col.addWidget(CodeBlock(lang, content))
                continue

            bubble = QLabel(content)
            bubble.setWordWrap(True)
            bubble.setMaximumWidth(560)
            bubble.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            bg = VIOLET if user else SOFT
            fg = "white" if user else TEXT
            bubble.setStyleSheet(
                f"background: {bg}; color: {fg}; border-radius: 14px; "
                f"padding: 10px 14px; font-size: 14px;"
            )
            row = QHBoxLayout()
            if user:
                row.addStretch()
                row.addWidget(bubble)
            else:
                row.addWidget(bubble)
                row.addStretch()
            col.addLayout(row)


class App(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setWindowTitle("Veyra")
        self.resize(1100, 700)
        self.setMinimumSize(760, 480)
        self.busy = False
        self.current = None
        self.chats = []
        self.worker = None
        self.settings = load_settings()
        self.load()
        self.build_ui()
        self.refresh_list()
        if self.chats:
            self.select(0)
        else:
            self.new_chat()

    # ---------- Layout ----------

    def build_ui(self):
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)

        outer = QVBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # Custom window bar at the very top
        self.titlebar = TitleBar(self)
        outer.addWidget(self.titlebar)

        content = QWidget()
        cl = QVBoxLayout(content)
        cl.setContentsMargins(20, 14, 20, 0)
        cl.setSpacing(14)
        outer.addWidget(content, 1)

        # Toolbar: current chat name, settings, new chat
        top = QHBoxLayout()
        self.header = QLabel("New chat")
        self.header.setStyleSheet(f"color: {TEXT}; font-size: 18px; font-weight: 700;")
        top.addWidget(self.header)
        top.addStretch()

        gear = QPushButton("⚙")
        gear.setObjectName("ghost")
        gear.setFixedSize(40, 40)
        gear.setToolTip("Settings")
        gear.setCursor(Qt.CursorShape.PointingHandCursor)
        gear.clicked.connect(self.open_settings)
        top.addWidget(gear)
        top.addSpacing(8)

        new_btn = QPushButton("+ New chat")
        new_btn.setObjectName("primary")
        new_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        new_btn.clicked.connect(self.new_chat)
        top.addWidget(new_btn)
        cl.addLayout(top)

        body = QHBoxLayout()
        body.setSpacing(14)

        # Sidebar
        side = QFrame()
        side.setObjectName("panel")
        side.setFixedWidth(250)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(14, 16, 14, 14)
        sl.setSpacing(10)
        heading = QLabel("CHATS")
        heading.setObjectName("muted")
        self.listbox = QListWidget()
        self.listbox.setSpacing(2)
        self.listbox.currentRowChanged.connect(self.on_select)
        del_btn = QPushButton("Delete chat")
        del_btn.setObjectName("ghost")
        del_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        del_btn.clicked.connect(self.delete_chat)
        sl.addWidget(heading)
        sl.addWidget(self.listbox, 1)
        sl.addWidget(del_btn)
        body.addWidget(side)

        # Chat panel
        main = QFrame()
        main.setObjectName("panel")
        ml = QVBoxLayout(main)
        ml.setContentsMargins(16, 14, 16, 14)
        ml.setSpacing(10)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.chat_body = QWidget()
        self.chat_body.setObjectName("chatbody")
        self.chat_layout = QVBoxLayout(self.chat_body)
        self.chat_layout.setContentsMargins(12, 12, 12, 12)
        self.chat_layout.addStretch()  # keeps messages stacked at the top
        self.scroll.setWidget(self.chat_body)
        ml.addWidget(self.scroll, 1)

        row = QHBoxLayout()
        row.setSpacing(10)
        self.entry = QLineEdit()
        self.entry.setObjectName("input")
        self.entry.setPlaceholderText("Message Veyra...")
        self.entry.returnPressed.connect(self.send)
        self.send_btn = QPushButton("Send")
        self.send_btn.setObjectName("primary")
        self.send_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.send_btn.clicked.connect(self.send)
        row.addWidget(self.entry, 1)
        row.addWidget(self.send_btn)
        ml.addLayout(row)

        self.status = QLabel("Ready")
        self.status.setObjectName("status")
        self.set_status("Ready", MUTED)
        ml.addWidget(self.status)

        body.addWidget(main, 1)
        cl.addLayout(body, 1)

        # Bottom-right corner grip for resizing the frameless window
        foot = QHBoxLayout()
        foot.setContentsMargins(0, 0, 0, 0)
        foot.addStretch()
        foot.addWidget(QSizeGrip(self), 0, Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignRight)
        cl.addLayout(foot)

    def set_status(self, text, color):
        self.status.setText(text)
        self.status.setStyleSheet(f"color: {color}; font-size: 12px;")

    # ---------- Settings ----------

    def open_settings(self):
        dialog = SettingsDialog(self, self.settings)
        if dialog.exec():
            self.settings = dialog.values()
            save_settings(self.settings)
            self.set_status("Settings saved", SUCCESS)

    # ---------- Saving ----------

    def load(self):
        try:
            self.chats = json.loads(CHAT_FILE.read_text())
        except (OSError, ValueError):
            self.chats = []

    def save(self):
        CHAT_FILE.write_text(json.dumps(self.chats, ensure_ascii=False, indent=1))

    def closeEvent(self, event):
        self.save()
        event.accept()

    # ---------- Chats ----------

    def refresh_list(self):
        self.listbox.blockSignals(True)
        self.listbox.clear()
        for c in self.chats:
            self.listbox.addItem(c["title"])
        self.listbox.blockSignals(False)

    def select(self, i):
        self.current = i
        self.listbox.blockSignals(True)
        self.listbox.setCurrentRow(i)
        self.listbox.blockSignals(False)
        self.show_chat()

    def on_select(self, row):
        if row >= 0 and row != self.current:
            self.current = row
            self.show_chat()

    def new_chat(self):
        self.chats.insert(0, {"title": "New chat", "messages": []})
        self.save()
        self.refresh_list()
        self.select(0)
        self.entry.setFocus()

    def delete_chat(self):
        if self.current is None:
            return
        del self.chats[self.current]
        self.current = None
        self.save()
        self.refresh_list()
        if self.chats:
            self.select(0)
        else:
            self.new_chat()

    def clear_all_chats(self):
        self.chats = []
        self.current = None
        self.save()
        self.new_chat()
        self.set_status("All chats deleted", WARNING)

    # ---------- Showing messages ----------

    def clear_chat_view(self):
        while self.chat_layout.count() > 1:  # keep the stretch at the end
            item = self.chat_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def show_chat(self):
        self.clear_chat_view()
        chat = self.chats[self.current]
        self.header.setText(chat["title"])
        messages = chat["messages"]
        if not messages:
            hint = QLabel("Start a conversation with Veyra")
            hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
            hint.setStyleSheet(f"color: {MUTED}; font-size: 14px; padding: 40px;")
            self.chat_layout.insertWidget(0, hint)
        for m in messages:
            self.chat_layout.insertWidget(
                self.chat_layout.count() - 1, MessageRow(m["role"], m["content"])
            )
        QTimer.singleShot(30, self.scroll_bottom)

    def scroll_bottom(self):
        bar = self.scroll.verticalScrollBar()
        bar.setValue(bar.maximum())

    # ---------- Sending messages ----------

    def send(self):
        if self.current is None or self.busy:
            return
        prompt = self.entry.text().strip()
        if not prompt:
            return

        chat = self.chats[self.current]
        if not chat["messages"]:
            chat["title"] = prompt[:30]
            self.listbox.item(self.current).setText(chat["title"])
            self.header.setText(chat["title"])

        chat["messages"].append({"role": "user", "content": prompt})
        self.entry.clear()
        self.show_chat()

        s = self.settings
        history = [{"role": "system", "content": s["system"]}] + \
            chat["messages"][-int(s["memory"]):]
        self.busy = True
        self.send_btn.setEnabled(False)
        self.set_status("Veyra is thinking...", WARNING)

        self.worker = AskWorker(chat, history, dict(s))
        self.worker.done.connect(self.finish)
        self.worker.start()

    def finish(self, chat, reply):
        chat["messages"].append({"role": "assistant", "content": reply})
        self.busy = False
        self.send_btn.setEnabled(True)
        self.set_status("Ready", SUCCESS)
        self.save()
        if self.current is not None and self.chats[self.current] is chat:
            self.show_chat()


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    window = App()
    window.show()
    sys.exit(app.exec())