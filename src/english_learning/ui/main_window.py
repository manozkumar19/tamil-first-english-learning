"""Main PySide6 window implementing onboarding, home, roadmap, lessons, voice tutor, vocab, avatar, and settings."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor, QFont, QIcon, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from .. import APP_DISPLAY_NAME, APP_VERSION
from ..avatar3d import (
    ACCESSORY_STYLES,
    GLASSES_STYLES,
    HAIRSTYLES,
    OUTFIT_PALETTES,
    OUTFIT_STYLES,
    Avatar3DWidget,
)
from ..config import (
    CLOUD_MODE_FREE_PUBLIC,
    CLOUD_MODE_LOCAL_ONLY,
    STAGE_LABELS_TA,
    STAGES,
    AppPaths,
)
from ..curriculum import search_grammar_index
from ..database import LearningDatabase, local_today_str
from ..setup_manager import SetupManager
from ..speech import SpeechEngine, split_bilingual_segments
from ..teacher import TeacherEngine, grade_mcq_or_text, grade_writing_or_speaking
from ..topic_catalog import GRAMMAR_INDEX_CATEGORIES
from .widgets import MicIndicatorWidget, StyledCard

APP_STYLESHEET = """
QMainWindow, QWidget {
    background-color: #FAF6EC;
    color: #1A2B2B;
    font-family: "Nirmala UI", "Segoe UI", sans-serif;
    font-size: 10.5pt;
}
#StyledCard {
    background-color: #FFFFFF;
    border: 1px solid #D9E4E2;
    border-radius: 12px;
    padding: 12px;
}
QPushButton {
    background-color: #0D5C5C;
    color: #FAF6EC;
    border: none;
    border-radius: 8px;
    padding: 8px 14px;
    font-weight: 600;
}
QPushButton:hover {
    background-color: #127373;
}
QPushButton:disabled {
    background-color: #A9BABA;
    color: #EEF3F2;
}
QPushButton#SecondaryBtn {
    background-color: #E7F0EE;
    color: #0D5C5C;
    border: 1px solid #B8CFCC;
}
QPushButton#DangerBtn {
    background-color: #9E2B2B;
    color: #FFFFFF;
}
QLineEdit, QTextEdit, QComboBox, QListWidget {
    background-color: #FFFFFF;
    border: 1px solid #C6D6D4;
    border-radius: 6px;
    padding: 6px;
}
QLabel#HeaderTitle {
    font-size: 16pt;
    font-weight: 700;
    color: #0D5C5C;
}
QLabel#SectionTitle {
    font-size: 12.5pt;
    font-weight: 700;
    color: #0D5C5C;
}
"""

STATUS_BADGES = {
    "completed": ("முடிந்தது · Completed", "#1B6E41"),
    "available": ("தற்போது · Current", "#0D5C5C"),
    "in_progress": ("தொடர்கிறது · Current", "#0D5C5C"),
    "revision_needed": ("திருப்புதல் · Revision", "#9A6700"),
    "locked": ("வரவிருப்பது · Upcoming", "#6B7B7B"),
}


class MainWindow(QMainWindow):
    lip_level_signal = Signal(float)
    mic_level_signal = Signal(float)
    speech_done_signal = Signal()

    def __init__(
        self,
        paths: AppPaths,
        db: LearningDatabase,
        speech: SpeechEngine,
        teacher: TeacherEngine,
        setup_mgr: SetupManager,
    ) -> None:
        super().__init__()
        self.paths = paths
        self.db = db
        self.speech = speech
        self.teacher = teacher
        self.setup_mgr = setup_mgr

        self.active_topic: dict[str, Any] | None = None
        self.active_vocab_card: dict[str, Any] | None = None
        self.active_revision_cards: list[dict[str, Any]] = []
        self.active_revision_index: int = 0
        self.subtitles_enabled: bool = True
        self.allow_other_vocab_stages: bool = False
        self.pending_spoken_transcript: str = ""
        self._mic_recording: bool = False
        self._last_narration_segments: list[tuple[str, str]] = []

        self.setWindowTitle(f"{APP_DISPLAY_NAME} v{APP_VERSION}")
        self.resize(1180, 760)
        self.setStyleSheet(APP_STYLESHEET)
        self._apply_window_icon()

        self.lip_level_signal.connect(self._on_lip_level)
        self.mic_level_signal.connect(self._on_mic_level)
        self.speech_done_signal.connect(self._on_speech_done)

        self._build_shell()
        self._initial_route()

    def _apply_window_icon(self) -> None:
        icon_file = self.paths.icon_ico_path if self.paths.icon_ico_path.exists() else self.paths.logo_png_path
        if icon_file.exists():
            self.setWindowIcon(QIcon(str(icon_file)))

    def _build_shell(self) -> None:
        central = QWidget()
        root_layout = QHBoxLayout(central)
        root_layout.setContentsMargins(12, 12, 12, 12)
        root_layout.setSpacing(12)

        # Left column: persistent brand + 3D Avatar + mic indicator + quick navigation
        left_panel = StyledCard()
        left_panel.setFixedWidth(280)
        left_lay = QVBoxLayout(left_panel)

        brand_row = QHBoxLayout()
        logo_lbl = QLabel()
        if self.paths.logo_png_path.exists():
            pix = QPixmap(str(self.paths.logo_png_path)).scaled(
                42, 42, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
            )
            logo_lbl.setPixmap(pix)
        brand_title = QLabel("தமிழ் வழி ஆங்கிலம்\nTamil First English")
        brand_title.setFont(QFont("Nirmala UI", 10, QFont.Weight.Bold))
        brand_row.addWidget(logo_lbl)
        brand_row.addWidget(brand_title, 1)
        left_lay.addLayout(brand_row)

        self.avatar_widget = Avatar3DWidget(self.db.get_avatar_config())
        left_lay.addWidget(self.avatar_widget)

        # Visual mic indicator only (omits 'teacher speaking/listening' text labels)
        mic_bar = QHBoxLayout()
        self.mic_indicator = MicIndicatorWidget()
        self.btn_stop_audio = QPushButton("நிறுத்து / Interrupt")
        self.btn_stop_audio.setObjectName("SecondaryBtn")
        self.btn_stop_audio.clicked.connect(self._interrupt_teacher_audio)
        mic_bar.addWidget(self.mic_indicator)
        mic_bar.addWidget(self.btn_stop_audio, 1)
        left_lay.addLayout(mic_bar)

        nav_buttons = [
            ("முகப்பு · Home", "home"),
            ("பாடம் · Lesson", "lesson"),
            ("இன்றைய வார்த்தைகள் · Words", "vocab"),
            ("திருப்புதல் · Revision", "revision"),
            ("ஆசிரியருடன் பேசு · Voice", "teacher"),
            ("பாடப்பாதை · Roadmap", "roadmap"),
            ("என் தவறுகள் · Mistakes", "mistakes"),
            ("அவதார் · Avatar", "avatar"),
            ("அமைப்புகள் · Settings & Setup", "settings"),
        ]
        for label, key in nav_buttons:
            btn = QPushButton(label)
            btn.setObjectName("SecondaryBtn")
            btn.clicked.connect(lambda _chk=False, k=key: self.navigate(k))
            left_lay.addWidget(btn)
        left_lay.addStretch(1)

        self.stack = QStackedWidget()
        self.pages: dict[str, QWidget] = {
            "onboarding": self._build_onboarding_page(),
            "home": self._build_home_page(),
            "roadmap": self._build_roadmap_page(),
            "lesson": self._build_lesson_page(),
            "teacher": self._build_teacher_page(),
            "vocab": self._build_vocab_page(),
            "revision": self._build_revision_page(),
            "mistakes": self._build_mistakes_page(),
            "avatar": self._build_avatar_page(),
            "settings": self._build_settings_page(),
        }
        for page in self.pages.values():
            self.stack.addWidget(page)

        root_layout.addWidget(left_panel)
        root_layout.addWidget(self.stack, 1)
        self.setCentralWidget(central)

    def _initial_route(self) -> None:
        if not self.db.get_setting("onboarded", False):
            self.navigate("onboarding")
        else:
            self.navigate("home")

    def navigate(self, key: str) -> None:
        if key == "home":
            self._refresh_home()
        elif key == "roadmap":
            self._refresh_roadmap()
        elif key == "lesson":
            if self.active_topic is None:
                self.open_topic(self.db.get_current_topic_id(), is_preview=False)
            else:
                self._render_active_topic()
        elif key == "vocab":
            self._refresh_vocab_screen()
        elif key == "revision":
            self._refresh_revision_screen()
        elif key == "mistakes":
            self._refresh_mistakes()
        elif key == "settings":
            self._refresh_settings()
        self.stack.setCurrentWidget(self.pages[key])

    # ------------------------------------------------------------------
    # Onboarding (Default Start from Zero + Optional Placement Test)
    # ------------------------------------------------------------------
    def _build_onboarding_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        title = QLabel("வரவேற்கிறோம்! Tamil First English Learning")
        title.setObjectName("HeaderTitle")
        lay.addWidget(title)

        card_zero = StyledCard()
        cz_lay = QVBoxLayout(card_zero)
        cz_lay.addWidget(QLabel("<b>தொடக்கத்தில் இருந்து கற்க (Start from Zero — Default)</b>"))
        cz_lay.addWidget(QLabel("தேர்வு எதுவும் இல்லாமல் Zero/Pre-A1 முதல் பாடத்தில் இருந்து நேரடியாகத் தொடங்கலாம்."))
        btn_zero = QPushButton("Start from Zero · இப்போதே தொடங்கு")
        btn_zero.clicked.connect(self._onboard_start_zero)
        cz_lay.addWidget(btn_zero)
        lay.addWidget(card_zero)

        card_place = StyledCard()
        cp_lay = QVBoxLayout(card_place)
        cp_lay.addWidget(QLabel("<b>விருப்ப நிலை மதிப்பீடு (Optional Placement Test)</b>"))
        cp_lay.addWidget(QLabel("Listening, Speaking, Reading, Grammar அடிப்படையில் உங்கள் தொடக்க நிலையைப் பரிந்துரைக்க:"))

        self.place_q1 = QComboBox()
        self.place_q1.addItems(["I go to college / She goes to college", "I goes to college / She go to college"])
        self.place_q2 = QComboBox()
        self.place_q2.addItems(["Although it rained, we practised", "Although it rained, but we practised"])
        self.place_q3 = QComboBox()
        self.place_q3.addItems(["Had I known earlier, I would have helped", "If I would know earlier, I helped"])
        self.place_read = QLineEdit()
        self.place_read.setPlaceholderText("உங்களைப் பற்றி ஒரு சிறிய ஆங்கில வாக்கியம் எழுதுங்கள் (Reading/Writing check)...")
        self.place_speak_btn = QPushButton("பேசும் சோதனை (Optional Mic Check)")
        self.place_speak_btn.setObjectName("SecondaryBtn")
        self.place_speak_lbl = QLabel("Speaking check: மைக் இருந்தால் பேசிச் சோதிக்கலாம், அல்லது skip செய்யலாம்.")
        self.place_speak_btn.clicked.connect(self._placement_mic_probe)

        cp_lay.addWidget(QLabel("1. Grammar (Present): சரியானதைத் தேர்ந்தெடுக்கவும்:"))
        cp_lay.addWidget(self.place_q1)
        cp_lay.addWidget(QLabel("2. Grammar (Linking): சரியானதைத் தேர்ந்தெடுக்கவும்:"))
        cp_lay.addWidget(self.place_q2)
        cp_lay.addWidget(QLabel("3. Grammar (Advanced): சரியானதைத் தேர்ந்தெடுக்கவும்:"))
        cp_lay.addWidget(self.place_q3)
        cp_lay.addWidget(self.place_read)
        cp_lay.addWidget(self.place_speak_btn)
        cp_lay.addWidget(self.place_speak_lbl)

        btn_place = QPushButton("மதிப்பீட்டின்படி நிலை பரிந்துரை செய்")
        btn_place.clicked.connect(self._onboard_with_placement)
        cp_lay.addWidget(btn_place)
        lay.addWidget(card_place)
        lay.addStretch(1)
        return w

    def _placement_mic_probe(self) -> None:
        ok = self.speech.has_microphone()
        self.place_speak_lbl.setText(
            "Microphone தயாராக உள்ளது! அடுத்ததாக ஆசிரியருடன் பேசலாம்."
            if ok
            else "Microphone இணைக்கப்படவில்லை; எழுத்து & தேர்வுப் பாடங்களைத் தொடர்ந்து செய்யலாம்."
        )

    def _onboard_start_zero(self) -> None:
        tid = self.db.apply_onboarding("Zero")
        self.open_topic(tid, is_preview=False)
        self.navigate("home")

    def _onboard_with_placement(self) -> None:
        score = 0
        if self.place_q1.currentIndex() == 0:
            score += 1
        if self.place_q2.currentIndex() == 0:
            score += 1
        if self.place_q3.currentIndex() == 0:
            score += 1
        if len(self.place_read.text().split()) >= 4:
            score += 1

        if score <= 1:
            stage = "Zero"
        elif score == 2:
            stage = "Beginner"
        elif score == 3:
            stage = "Elementary"
        else:
            stage = "Intermediate"

        tid = self.db.apply_onboarding(stage, placement_score=score)
        QMessageBox.information(
            self,
            "பரிந்துரைக்கப்படும் நிலை",
            f"உங்கள் பரிந்துரை நிலை: {STAGE_LABELS_TA[stage]}\nமுந்தைய நிலைப் பாடங்கள் அனைத்தும் திருப்புதலுக்குத் திறந்திருக்கும்.",
        )
        self.open_topic(tid, is_preview=False)
        self.navigate("home")

    # ------------------------------------------------------------------
    # Home Screen (5 Core Actions + Progress Status)
    # ------------------------------------------------------------------
    def _build_home_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)

        title = QLabel("முகப்பு · Home Dashboard")
        title.setObjectName("HeaderTitle")
        lay.addWidget(title)

        self.home_status_card = StyledCard()
        hs_lay = QVBoxLayout(self.home_status_card)
        self.home_stage_lbl = QLabel()
        self.home_topic_lbl = QLabel()
        self.home_unlock_lbl = QLabel()
        self.home_progress_bar = QProgressBar()
        hs_lay.addWidget(self.home_stage_lbl)
        hs_lay.addWidget(self.home_topic_lbl)
        hs_lay.addWidget(self.home_unlock_lbl)
        hs_lay.addWidget(self.home_progress_bar)
        lay.addWidget(self.home_status_card)

        grid = QGridLayout()
        self.btn_home_continue = QPushButton("Continue learning\nகற்றலைத் தொடர்")
        self.btn_home_words = QPushButton("Today's words\nஇன்றைய வார்த்தைகள்")
        self.btn_home_teacher = QPushButton("Talk to teacher\nஆசிரியருடன் பேசு (Voice)")
        self.btn_home_revision = QPushButton("Revision\nதிருப்புதல்")
        self.btn_home_roadmap = QPushButton("My roadmap\nஎன் பாடப்பாதை")

        for b in (
            self.btn_home_continue,
            self.btn_home_words,
            self.btn_home_teacher,
            self.btn_home_revision,
            self.btn_home_roadmap,
        ):
            b.setMinimumHeight(86)

        self.btn_home_continue.clicked.connect(
            lambda: (self.open_topic(self.db.get_current_topic_id(), is_preview=False), self.navigate("lesson"))
        )
        self.btn_home_words.clicked.connect(lambda: self.navigate("vocab"))
        self.btn_home_teacher.clicked.connect(lambda: self.navigate("teacher"))
        self.btn_home_revision.clicked.connect(lambda: self.navigate("revision"))
        self.btn_home_roadmap.clicked.connect(lambda: self.navigate("roadmap"))

        grid.addWidget(self.btn_home_continue, 0, 0)
        grid.addWidget(self.btn_home_words, 0, 1)
        grid.addWidget(self.btn_home_teacher, 1, 0)
        grid.addWidget(self.btn_home_revision, 1, 1)
        grid.addWidget(self.btn_home_roadmap, 2, 0, 1, 2)
        lay.addLayout(grid)
        lay.addStretch(1)
        return w

    def _refresh_home(self) -> None:
        tid = self.db.get_current_topic_id()
        topic = self.db.get_topic(tid)
        summary = self.db.get_curriculum_progress_summary()
        vstats = self.db.get_daily_vocab_stats()

        if topic:
            self.home_stage_lbl.setText(f"<b>தற்போதைய நிலை:</b> {STAGE_LABELS_TA.get(topic['stage'], topic['stage'])}")
            self.home_topic_lbl.setText(
                f"<b>தற்போதைய பாடம்:</b> {topic['topic_id']} · {topic['title']} "
                f"(சேமித்த பயிற்சி நிலை: {topic['last_exercise_index']})"
            )
            self.home_unlock_lbl.setText(
                f"<b>அடுத்த நிலை திறக்க (Next unlock):</b> வழிகாட்டப்பட்ட பயிற்சி + மதிப்பீடு (8/10 அல்லது செயல்பாட்டுத் தேர்ச்சி)"
            )
        self.home_progress_bar.setMaximum(max(1, summary["total"]))
        self.home_progress_bar.setValue(summary["completed"])
        self.home_progress_bar.setFormat(f"முடித்த பாடங்கள்: {summary['completed']} / {summary['total']}")

        if vstats.studied_today >= vstats.daily_goal:
            w_txt = f"Today's words · இன்று {vstats.studied_today} புதிய வார்த்தைகள் படித்தீர்கள் (இலக்கு {vstats.daily_goal} முடிந்தது!)"
        else:
            w_txt = f"Today's words · {vstats.studied_today} / {vstats.daily_goal} புதிய வார்த்தைகள்"
        self.btn_home_words.setText(w_txt)
        self.btn_home_revision.setText(f"Revision · திருப்புதல் (இன்று {vstats.due_revision_count} வார்த்தைகள்)")

    # ------------------------------------------------------------------
    # Dual Curriculum Views (Learning Order + Searchable Grammar Index)
    # ------------------------------------------------------------------
    def _build_roadmap_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        title = QLabel("என் பாடப்பாதை · Curriculum Roadmap (580 Topics)")
        title.setObjectName("HeaderTitle")
        lay.addWidget(title)

        tabs = QTabWidget()

        # Tab 1: Learning order
        tab_order = QWidget()
        to_lay = QVBoxLayout(tab_order)
        self.roadmap_stage_filter = QComboBox()
        self.roadmap_stage_filter.addItem("All Stages (6 நிலைகள் · 580 தலைப்புகள்)", "ALL")
        for s in STAGES:
            self.roadmap_stage_filter.addItem(STAGE_LABELS_TA[s], s)
        self.roadmap_stage_filter.currentIndexChanged.connect(self._refresh_roadmap)
        to_lay.addWidget(self.roadmap_stage_filter)

        self.roadmap_list = QListWidget()
        self.roadmap_list.itemDoubleClicked.connect(self._on_roadmap_item_activated)
        to_lay.addWidget(self.roadmap_list, 1)

        btn_open_order = QPushButton("தேர்ந்தெடுத்த பாடத்தைத் திற / Preview")
        btn_open_order.clicked.connect(lambda: self._on_roadmap_item_activated(self.roadmap_list.currentItem()))
        to_lay.addWidget(btn_open_order)
        tabs.addTab(tab_order, "கற்றல் வரிசை · Learning Order")

        # Tab 2: Searchable grammar index
        tab_index = QWidget()
        ti_lay = QVBoxLayout(tab_index)
        search_bar = QHBoxLayout()
        self.index_category_combo = QComboBox()
        self.index_category_combo.addItem("All Grammar Categories", "")
        for cat, meta in GRAMMAR_INDEX_CATEGORIES.items():
            self.index_category_combo.addItem(f"{cat} ({meta['tamil_label']})", cat)
        self.index_search_input = QLineEdit()
        self.index_search_input.setPlaceholderText("தேடுக: Tenses, Present, Past, Passive, Articles, Tamil...")
        self.index_category_combo.currentIndexChanged.connect(self._refresh_grammar_index)
        self.index_search_input.textChanged.connect(self._refresh_grammar_index)
        search_bar.addWidget(self.index_category_combo)
        search_bar.addWidget(self.index_search_input, 1)
        ti_lay.addLayout(search_bar)

        self.index_list = QListWidget()
        self.index_list.itemDoubleClicked.connect(self._on_roadmap_item_activated)
        ti_lay.addWidget(self.index_list, 1)

        btn_open_idx = QPushButton("இலக்கணத் தலைப்பைத் திற / Preview")
        btn_open_idx.clicked.connect(lambda: self._on_roadmap_item_activated(self.index_list.currentItem()))
        ti_lay.addWidget(btn_open_idx)
        tabs.addTab(tab_index, "தேடும் இலக்கண அகராதி · Searchable Grammar Index")

        lay.addWidget(tabs, 1)
        return w

    def _populate_topic_list(self, widget: QListWidget, topics: list[dict[str, Any]]) -> None:
        widget.clear()
        for t in topics:
            status = t.get("status", "locked")
            badge_text, color_hex = STATUS_BADGES.get(status, STATUS_BADGES["locked"])
            label = (
                f"[{t['topic_id']}] {t['stage']} · Unit {t['unit_code']} · "
                f"{t['title']}   —   ({badge_text})"
            )
            item = QListWidgetItem(label)
            item.setData(Qt.ItemDataRole.UserRole, t["topic_id"])
            item.setForeground(QColor(color_hex))
            widget.addItem(item)

    def _refresh_roadmap(self) -> None:
        all_topics = self.db.get_all_topics()
        stage_val = self.roadmap_stage_filter.currentData()
        if stage_val and stage_val != "ALL":
            filtered = [t for t in all_topics if t["stage"] == stage_val]
        else:
            filtered = all_topics
        self._populate_topic_list(self.roadmap_list, filtered)
        self._refresh_grammar_index()

    def _refresh_grammar_index(self) -> None:
        all_topics = self.db.get_all_topics()
        cat = self.index_category_combo.currentData() or None
        q = self.index_search_input.text()
        matched = search_grammar_index(all_topics, query=q, category_name=cat)
        self._populate_topic_list(self.index_list, matched)

    def _on_roadmap_item_activated(self, item: QListWidgetItem | None) -> None:
        if item is None:
            return
        tid = item.data(Qt.ItemDataRole.UserRole)
        topic = self.db.get_topic(tid)
        if not topic:
            return
        is_preview = topic.get("status") == "locked"
        self.open_topic(tid, is_preview=is_preview)
        self.navigate("lesson")

    # ------------------------------------------------------------------
    # Lesson, Audio Controls, Guided Practice, Assessment & Interrupt/Resume
    # ------------------------------------------------------------------
    def _build_lesson_page(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        w = QWidget()
        lay = QVBoxLayout(w)

        self.lesson_header_lbl = QLabel("பாடம்")
        self.lesson_header_lbl.setObjectName("HeaderTitle")
        self.lesson_status_banner = QLabel()
        lay.addWidget(self.lesson_header_lbl)
        lay.addWidget(self.lesson_status_banner)

        # Teaching card
        teach_card = StyledCard()
        tc_lay = QVBoxLayout(teach_card)
        self.lesson_outcome_lbl = QLabel()
        self.lesson_outcome_lbl.setWordWrap(True)
        self.lesson_expl_lbl = QLabel()
        self.lesson_expl_lbl.setWordWrap(True)
        self.lesson_example_lbl = QLabel()
        self.lesson_example_lbl.setWordWrap(True)
        self.lesson_contrast_lbl = QLabel()
        self.lesson_contrast_lbl.setWordWrap(True)

        audio_row = QHBoxLayout()
        btn_play = QPushButton("விளக்கம் கேள் (Play)")
        btn_slow = QPushButton("மெதுவாக (Slower)")
        btn_slow.setObjectName("SecondaryBtn")
        btn_replay = QPushButton("மீண்டும் (Replay)")
        btn_replay.setObjectName("SecondaryBtn")
        self.chk_subtitles = QCheckBox("Subtitles (உபதலைப்பு)")
        self.chk_subtitles.setChecked(True)
        self.chk_subtitles.toggled.connect(self._toggle_subtitles)
        btn_interrupt_q = QPushButton("குறுக்கிட்டு கேள்வி கேள்")
        btn_interrupt_q.setObjectName("SecondaryBtn")

        btn_play.clicked.connect(lambda: self._play_topic_audio(slow=False))
        btn_slow.clicked.connect(lambda: self._play_topic_audio(slow=True))
        btn_replay.clicked.connect(self._replay_last_audio)
        btn_interrupt_q.clicked.connect(self._interrupt_into_teacher_chat)

        for b in (btn_play, btn_slow, btn_replay, btn_interrupt_q):
            audio_row.addWidget(b)
        audio_row.addWidget(self.chk_subtitles)

        tc_lay.addWidget(self.lesson_outcome_lbl)
        tc_lay.addWidget(self.lesson_expl_lbl)
        tc_lay.addWidget(self.lesson_example_lbl)
        tc_lay.addWidget(self.lesson_contrast_lbl)
        tc_lay.addLayout(audio_row)
        lay.addWidget(teach_card)

        # Guided practice card
        prac_card = StyledCard()
        pc_lay = QVBoxLayout(prac_card)
        pc_lay.addWidget(QLabel("<b>வழிகாட்டப்பட்ட பயிற்சி · Guided Practice</b>"))
        self.practice_prompt_lbl = QLabel()
        self.practice_prompt_lbl.setWordWrap(True)
        self.practice_combo = QComboBox()
        btn_check_prac = QPushButton("பயிற்சியைச் சரிபார்")
        btn_check_prac.clicked.connect(self._check_guided_practice)
        self.practice_fb_lbl = QLabel()
        self.practice_fb_lbl.setWordWrap(True)
        pc_lay.addWidget(self.practice_prompt_lbl)
        pc_lay.addWidget(self.practice_combo)
        pc_lay.addWidget(btn_check_prac)
        pc_lay.addWidget(self.practice_fb_lbl)
        lay.addWidget(prac_card)

        # Assessment card (supports MCQ, Speaking confirmation, and Writing input)
        assess_card = StyledCard()
        ac_lay = QVBoxLayout(assess_card)
        ac_lay.addWidget(QLabel("<b>மதிப்பீடு · Lesson Assessment</b>"))
        self.assess_criterion_lbl = QLabel()
        self.assess_criterion_lbl.setWordWrap(True)
        self.assess_q_lbl = QLabel()
        self.assess_q_lbl.setWordWrap(True)
        self.assess_combo = QComboBox()
        self.assess_writing_input = QTextEdit()
        self.assess_writing_input.setFixedHeight(72)
        self.assess_writing_input.setPlaceholderText("எழுத்துப் பயிற்சிக்கு இங்கே உங்கள் ஆங்கில வாக்கியத்தைத் தட்டச்சு செய்யவும்...")

        speak_assess_row = QHBoxLayout()
        self.btn_assess_mic = QPushButton("பேசிப் பதிலளி (Voice Answer)")
        self.btn_assess_mic.setObjectName("SecondaryBtn")
        self.btn_assess_mic.clicked.connect(self._toggle_assess_mic)
        self.assess_transcript_lbl = QLabel()
        self.btn_confirm_transcript = QPushButton("Transcript உறுதி செய்")
        self.btn_confirm_transcript.setObjectName("SecondaryBtn")
        self.btn_confirm_transcript.clicked.connect(self._submit_confirmed_spoken_assessment)
        self.btn_confirm_transcript.setVisible(False)
        speak_assess_row.addWidget(self.btn_assess_mic)
        speak_assess_row.addWidget(self.assess_transcript_lbl, 1)
        speak_assess_row.addWidget(self.btn_confirm_transcript)

        btn_submit_assess = QPushButton("மதிப்பீட்டைச் சமர்ப்பி · Submit Assessment")
        btn_submit_assess.clicked.connect(self._submit_assessment)
        self.assess_fb_lbl = QLabel()
        self.assess_fb_lbl.setWordWrap(True)

        ac_lay.addWidget(self.assess_criterion_lbl)
        ac_lay.addWidget(self.assess_q_lbl)
        ac_lay.addWidget(self.assess_combo)
        ac_lay.addWidget(self.assess_writing_input)
        ac_lay.addLayout(speak_assess_row)
        ac_lay.addWidget(btn_submit_assess)
        ac_lay.addWidget(self.assess_fb_lbl)
        lay.addWidget(assess_card)

        scroll.setWidget(w)
        return scroll

    def open_topic(self, topic_id: str, is_preview: bool = False) -> None:
        topic = self.db.get_topic(topic_id)
        if topic is None:
            return
        self.active_topic = topic
        self._active_is_preview = is_preview
        self._render_active_topic()

    def _render_active_topic(self) -> None:
        t = self.active_topic
        if not t:
            return
        self.lesson_header_lbl.setText(f"{t['topic_id']} · {t['title']}")
        status = t.get("status", "locked")
        badge, _ = STATUS_BADGES.get(status, STATUS_BADGES["locked"])
        if status == "locked":
            self.lesson_status_banner.setText(
                f"<b>முன்னோட்டம் (Preview Mode):</b> இந்தப் பாடம் இன்னும் திறக்கப்படவில்லை ({badge}). "
                "படிக்கலாம் & கேட்கலாம்; முந்தைய பாடங்களை முடித்த பின் இது திறக்கும்."
            )
        else:
            self.lesson_status_banner.setText(
                f"<b>நிலை:</b> {t['stage']} · {t['parent_lesson_id']} ({t['parent_lesson_title']}) · {badge}"
            )
        self.lesson_outcome_lbl.setText(f"<b>கற்றல் இலக்கு:</b> {t['learner_outcome']}")
        self.lesson_expl_lbl.setText(t["tamil_explanation"])
        self.lesson_expl_lbl.setVisible(self.subtitles_enabled)
        self.lesson_example_lbl.setText(
            f"<b>English Example:</b> {t['english_example']}<br><b>தமிழ் பொருள்:</b> {t['tamil_meaning']}"
        )
        cp = t.get("contrast_pair")
        if cp:
            self.lesson_contrast_lbl.setText(
                f"<b>ஒப்பீடு:</b> <i>{cp['form_a']}</i> vs <i>{cp['form_b']}</i> — {cp['difference_ta']}"
            )
            self.lesson_contrast_lbl.setVisible(True)
        else:
            self.lesson_contrast_lbl.setVisible(False)

        gp = t["guided_practice"]
        self.practice_prompt_lbl.setText(gp["prompt_ta"])
        self.practice_combo.clear()
        self.practice_combo.addItems(gp["options"])
        self.practice_fb_lbl.setText(
            "வழிகாட்டப்பட்ட பயிற்சி முடிந்தது." if t.get("practice_done") else ""
        )

        assess = t["assessment"]
        self.assess_criterion_lbl.setText(
            f"<b>தேர்ச்சி விதி:</b> {assess['scoring_criterion']} "
            "(10-கேள்வித் தேர்வில் குறைந்தது 8/10 அவசியம்)"
        )
        self.assess_q_lbl.setText(assess["question"])
        self.assess_combo.clear()
        self.assess_combo.addItems(assess["options"])
        is_writing = assess.get("task_type") == "writing"
        self.assess_writing_input.setVisible(is_writing)
        self.assess_combo.setVisible(not is_writing)
        self.assess_fb_lbl.setText("")

    def _toggle_subtitles(self, checked: bool) -> None:
        self.subtitles_enabled = checked
        self.lesson_expl_lbl.setVisible(checked)

    def _play_topic_audio(self, slow: bool = False) -> None:
        if not self.active_topic:
            return
        segs = [(s["lang"], s["text"]) for s in self.active_topic.get("voice_narration", [])]
        self._last_narration_segments = segs
        self.avatar_widget.set_turn_state(speaking=True, listening=False)
        self.speech.speak_async(
            segs,
            slow=slow,
            lip_cb=self.lip_level_signal.emit,
            done_cb=self.speech_done_signal.emit,
        )

    def _replay_last_audio(self) -> None:
        if not self._last_narration_segments:
            self._play_topic_audio(slow=False)
            return
        self.avatar_widget.set_turn_state(speaking=True, listening=False)
        self.speech.speak_async(
            self._last_narration_segments,
            slow=False,
            lip_cb=self.lip_level_signal.emit,
            done_cb=self.speech_done_signal.emit,
        )

    def _interrupt_teacher_audio(self) -> None:
        self.speech.stop_speaking()
        self.avatar_widget.set_turn_state(speaking=False, listening=False)

    def _interrupt_into_teacher_chat(self) -> None:
        self._interrupt_teacher_audio()
        if self.active_topic:
            self.teacher.save_interrupt_point(
                self.active_topic["topic_id"],
                self.active_topic.get("last_exercise_index", 0),
            )
        self.navigate("teacher")

    def _check_guided_practice(self) -> None:
        if not self.active_topic:
            return
        gp = self.active_topic["guided_practice"]
        res = grade_mcq_or_text(
            self.practice_combo.currentText(),
            gp["answer_key"],
            tamil_feedback=gp["corrective_feedback_ta"],
            topic_id=self.active_topic["topic_id"],
        )
        self.practice_fb_lbl.setText(res.tamil_feedback)
        if res.passed:
            self.db.save_exercise_position(
                self.active_topic["topic_id"],
                exercise_index=1,
                practice_done=True,
                is_preview=(self.active_topic.get("status") == "locked"),
            )
            self.active_topic = self.db.get_topic(self.active_topic["topic_id"])

    def _submit_assessment(self) -> None:
        if not self.active_topic:
            return
        if self.active_topic.get("status") == "locked":
            QMessageBox.information(
                self,
                "முன்னோட்டம் (Preview)",
                "முன்னோட்டப் பாடத்தில் மதிப்பீடு unlock நிலையை மாற்றாது. தற்போதைய பாடத்தை முதலில் முடிக்கவும்.",
            )
            return
        if not self.active_topic.get("practice_done"):
            self.assess_fb_lbl.setText("முதலில் மேலே உள்ள வழிகாட்டப்பட்ட பயிற்சியை (Guided Practice) முடிக்கவும்.")
            return

        assess = self.active_topic["assessment"]
        if assess.get("task_type") == "writing":
            resp = self.assess_writing_input.toPlainText()
            res = grade_writing_or_speaking(
                resp,
                self.active_topic["target_keyword"],
                assess["scoring_criterion"],
                topic_id=self.active_topic["topic_id"],
            )
        else:
            resp = self.assess_combo.currentText()
            res = grade_mcq_or_text(
                resp,
                assess["answer_key"],
                assess.get("accepted_answers", []),
                assess["tamil_feedback"],
                topic_id=self.active_topic["topic_id"],
            )

        rec = self.db.record_assessment_attempt(
            topic_id=self.active_topic["topic_id"],
            question_index=1,
            task_type=assess.get("task_type", "mcq"),
            scoring_criterion=assess["scoring_criterion"],
            user_response=resp,
            score=res.score,
            max_score=res.max_score,
            passed=res.passed,
            tamil_correction=res.tamil_feedback,
        )
        if rec["unlocked_next"]:
            self.assess_fb_lbl.setText(
                f"{res.tamil_feedback}\n\nஅடுத்த பாடம் திறக்கப்பட்டது: {rec['unlocked_next']}!"
            )
        else:
            self.assess_fb_lbl.setText(res.tamil_feedback)
        self.active_topic = self.db.get_topic(self.active_topic["topic_id"])
        self._render_active_topic()

    def _toggle_assess_mic(self) -> None:
        if not self._mic_recording:
            if not self.speech.start_recording(level_cb=self.mic_level_signal.emit):
                self.assess_transcript_lbl.setText(
                    "Microphone கிடைக்கவில்லை — தட்டச்சு/தேர்வு மதிப்பீட்டைத் தொடரலாம்."
                )
                return
            self._mic_recording = True
            self.mic_indicator.set_state(True, 0.2)
            self.btn_assess_mic.setText("நிறுத்தி Transcript பார்")
        else:
            self._mic_recording = False
            self.mic_indicator.set_state(False, 0.0)
            self.btn_assess_mic.setText("பேசிப் பதிலளி (Voice Answer)")
            tr = self.speech.stop_recording_and_transcribe(
                save_recording=self.db.get_recording_consent(),
                session_tag=f"assess_{self.active_topic['topic_id'] if self.active_topic else 'test'}",
            )
            self.pending_spoken_transcript = tr.text
            if tr.text:
                self.assess_transcript_lbl.setText(f"உங்கள் பேச்சு: \"{tr.text}\" (Confirm or Re-record)")
                self.btn_confirm_transcript.setVisible(True)
            else:
                self.assess_transcript_lbl.setText(tr.error or "குரல் தெளிவாகப் பதிவாகவில்லை; மீண்டும் பேசவும்.")

    def _submit_confirmed_spoken_assessment(self) -> None:
        if not self.active_topic or not self.pending_spoken_transcript:
            return
        assess = self.active_topic["assessment"]
        res = grade_writing_or_speaking(
            self.pending_spoken_transcript,
            self.active_topic["target_keyword"],
            assess["scoring_criterion"],
            topic_id=self.active_topic["topic_id"],
        )
        self.db.record_assessment_attempt(
            topic_id=self.active_topic["topic_id"],
            question_index=1,
            task_type="spoken",
            scoring_criterion=assess["scoring_criterion"],
            user_response=self.pending_spoken_transcript,
            score=res.score,
            max_score=res.max_score,
            passed=res.passed,
            tamil_correction=res.tamil_feedback,
            transcript_confirmed=True,
        )
        self.assess_fb_lbl.setText(res.tamil_feedback)
        self.btn_confirm_transcript.setVisible(False)

    # ------------------------------------------------------------------
    # Talk to Teacher (Voice Input ONLY — Keyboard Chat Input Omitted)
    # ------------------------------------------------------------------
    def _build_teacher_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)

        title = QLabel("ஆசிரியருடன் பேசு · Voice Teacher (Tamil / Tanglish / English)")
        title.setObjectName("HeaderTitle")
        lay.addWidget(title)

        card = StyledCard()
        c_lay = QVBoxLayout(card)
        c_lay.addWidget(
            QLabel(
                "குரல் மூலம் மட்டுமே உரையாடலாம். பேசும்போது ஆசிரியர் குரலையும் உதடு அசைவையும் உடனே நிறுத்திப் பதில் அளிப்பார்."
            )
        )

        ctrl_row = QHBoxLayout()
        self.btn_teacher_mic = QPushButton("🎤 பேசத் தொடங்கு (Start Voice Conversation)")
        self.btn_teacher_mic.clicked.connect(self._toggle_teacher_mic)
        self.btn_teacher_end = QPushButton("உரையாடலை முடி (Release Mic)")
        self.btn_teacher_end.setObjectName("SecondaryBtn")
        self.btn_teacher_end.clicked.connect(self._end_teacher_conversation)
        self.btn_teacher_resume = QPushButton("பயிற்சிக்குத் திரும்பு (Resume Lesson)")
        self.btn_teacher_resume.setObjectName("SecondaryBtn")
        self.btn_teacher_resume.clicked.connect(self._resume_interrupted_lesson)

        ctrl_row.addWidget(self.btn_teacher_mic)
        ctrl_row.addWidget(self.btn_teacher_end)
        ctrl_row.addWidget(self.btn_teacher_resume)
        c_lay.addLayout(ctrl_row)

        self.teacher_transcript_lbl = QLabel("பதிவான கேள்வி இங்கே தோன்றும்.")
        self.teacher_transcript_lbl.setWordWrap(True)
        self.teacher_reply_box = QTextEdit()
        self.teacher_reply_box.setReadOnly(True)

        replay_row = QHBoxLayout()
        btn_t_replay = QPushButton("பதிலை மீண்டும் கேள்")
        btn_t_replay.setObjectName("SecondaryBtn")
        btn_t_replay.clicked.connect(self._replay_last_audio)
        btn_t_slow = QPushButton("மெதுவாகக் கேள்")
        btn_t_slow.setObjectName("SecondaryBtn")
        btn_t_slow.clicked.connect(self._speak_teacher_reply_slow)
        replay_row.addWidget(btn_t_replay)
        replay_row.addWidget(btn_t_slow)
        replay_row.addStretch(1)

        c_lay.addWidget(self.teacher_transcript_lbl)
        c_lay.addWidget(self.teacher_reply_box, 1)
        c_lay.addLayout(replay_row)
        lay.addWidget(card, 1)
        return w

    def _toggle_teacher_mic(self) -> None:
        if not self._mic_recording:
            # Interrupt any outgoing speech & lip motion immediately
            self._interrupt_teacher_audio()
            if not self.speech.start_recording(level_cb=self.mic_level_signal.emit):
                self.teacher_transcript_lbl.setText(
                    "Microphone கண்டறியப்படவில்லை. Settings → Mic / Setup சரிபார்க்கவும்."
                )
                return
            self._mic_recording = True
            self.mic_indicator.set_state(True, 0.25)
            self.avatar_widget.set_turn_state(speaking=False, listening=True)
            self.btn_teacher_mic.setText("⏹ நிறுத்தி பதில் கேள்")
        else:
            self._mic_recording = False
            self.mic_indicator.set_state(False, 0.0)
            self.btn_teacher_mic.setText("🎤 பேசத் தொடங்கு (Start Voice Conversation)")
            tr = self.speech.stop_recording_and_transcribe(
                save_recording=self.db.get_recording_consent(),
                session_tag="teacher_chat",
            )
            if not tr.text:
                self.teacher_transcript_lbl.setText(tr.error or "குரல் கேட்கவில்லை — மீண்டும் முயற்சிக்கவும்.")
                return
            self.teacher_transcript_lbl.setText(f"உங்கள் கேள்வி: {tr.text}")
            reply = self.teacher.answer_question(tr.text, active_topic=self.active_topic)
            full_text = reply.text_ta_en
            if reply.english_example:
                full_text += f"\n\nExample: {reply.english_example}"
            if reply.fallback_notice:
                full_text += f"\n\n({reply.fallback_notice})"
            self.teacher_reply_box.setPlainText(full_text)
            segs = split_bilingual_segments(full_text)
            self._last_narration_segments = segs
            self.avatar_widget.set_turn_state(speaking=True, listening=False)
            self.speech.speak_async(
                segs,
                slow=False,
                lip_cb=self.lip_level_signal.emit,
                done_cb=self.speech_done_signal.emit,
            )

    def _speak_teacher_reply_slow(self) -> None:
        if self._last_narration_segments:
            self.avatar_widget.set_turn_state(speaking=True, listening=False)
            self.speech.speak_async(
                self._last_narration_segments,
                slow=True,
                lip_cb=self.lip_level_signal.emit,
                done_cb=self.speech_done_signal.emit,
            )

    def _end_teacher_conversation(self) -> None:
        self._mic_recording = False
        self.speech.shutdown()
        self.mic_indicator.set_state(False, 0.0)
        self.avatar_widget.set_turn_state(speaking=False, listening=False)
        self.btn_teacher_mic.setText("🎤 பேசத் தொடங்கு (Start Voice Conversation)")

    def _resume_interrupted_lesson(self) -> None:
        tid, _ex = self.teacher.get_resume_point()
        if tid:
            self.open_topic(tid, is_preview=(self.db.get_topic(tid) or {}).get("status") == "locked")
        self.navigate("lesson")

    # ------------------------------------------------------------------
    # Today's Words (Daily goal 10, unlimited max, atomic immediate revision)
    # ------------------------------------------------------------------
    def _build_vocab_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        title = QLabel("இன்றைய வார்த்தைகள் · Today's Vocabulary (5,000-Word Bank)")
        title.setObjectName("HeaderTitle")
        lay.addWidget(title)

        self.vocab_counter_lbl = QLabel()
        self.vocab_counter_lbl.setObjectName("SectionTitle")
        lay.addWidget(self.vocab_counter_lbl)

        card = StyledCard()
        c_lay = QVBoxLayout(card)
        self.vocab_word_lbl = QLabel()
        self.vocab_word_lbl.setFont(QFont("Segoe UI", 22, QFont.Weight.Bold))
        self.vocab_meta_lbl = QLabel()
        self.vocab_meaning_lbl = QLabel()
        self.vocab_meaning_lbl.setFont(QFont("Nirmala UI", 14, QFont.Weight.Bold))
        self.vocab_example_lbl = QLabel()
        self.vocab_example_lbl.setWordWrap(True)

        btn_hear = QPushButton("🔊 உச்சரிப்பு & எடுத்துக்காட்டு கேள்")
        btn_hear.setObjectName("SecondaryBtn")
        btn_hear.clicked.connect(self._speak_active_vocab)

        actions = QHBoxLayout()
        self.btn_vocab_known = QPushButton("ஏற்கனவே தெரியும் (Already know)")
        self.btn_vocab_known.setObjectName("SecondaryBtn")
        self.btn_vocab_finished = QPushButton("படித்து முடித்தேன் · அடுத்த வார்த்தை")
        self.btn_vocab_known.clicked.connect(self._vocab_already_known)
        self.btn_vocab_finished.clicked.connect(self._vocab_finished_studying)
        actions.addWidget(self.btn_vocab_known)
        actions.addWidget(self.btn_vocab_finished, 1)

        c_lay.addWidget(self.vocab_word_lbl)
        c_lay.addWidget(self.vocab_meta_lbl)
        c_lay.addWidget(self.vocab_meaning_lbl)
        c_lay.addWidget(self.vocab_example_lbl)
        c_lay.addWidget(btn_hear)
        c_lay.addLayout(actions)
        lay.addWidget(card)

        self.vocab_exhaust_lbl = QLabel()
        self.vocab_exhaust_lbl.setWordWrap(True)
        lay.addWidget(self.vocab_exhaust_lbl)

        pack_row = QHBoxLayout()
        btn_open_other = QPushButton("மற்ற நிலை வார்த்தைகளைத் திற")
        btn_open_other.setObjectName("SecondaryBtn")
        btn_open_other.clicked.connect(self._enable_other_vocab_stages)
        btn_import_pack = QPushButton("இலவச Vocabulary Pack Import செய் (.json)")
        btn_import_pack.setObjectName("SecondaryBtn")
        btn_import_pack.clicked.connect(self._import_vocab_pack_file)
        pack_row.addWidget(btn_open_other)
        pack_row.addWidget(btn_import_pack)
        lay.addLayout(pack_row)
        lay.addStretch(1)
        return w

    def _refresh_vocab_screen(self) -> None:
        stats = self.db.get_daily_vocab_stats()
        if stats.studied_today < stats.daily_goal:
            txt = f"{stats.studied_today} / {stats.daily_goal} புதிய வார்த்தைகள் · மீதமுள்ள புதிய வார்த்தைகள்: {stats.remaining_unseen}"
        else:
            txt = (
                f"இன்று {stats.studied_today} புதிய வார்த்தைகள் படித்தீர்கள் (தினசரி இலக்கு 10 முடிந்தது — "
                f"வரம்பின்றி மேலும் படிக்கலாம்! மீதமுள்ளவை: {stats.remaining_unseen})"
            )
        self.vocab_counter_lbl.setText(txt)

        stage_pref = self.db.get_setting("onboarding_stage", "Zero")
        nxt = self.db.get_next_vocab_card(
            preferred_stage=stage_pref if not self.allow_other_vocab_stages else None,
            allow_other_stages=self.allow_other_vocab_stages,
        )
        if nxt["status"] == "ok":
            card = nxt["card"]
            self.active_vocab_card = card
            self.vocab_word_lbl.setText(card["word"])
            self.vocab_meta_lbl.setText(f"{card['id']} · {card['stage']} · {card['part_of_speech']}")
            self.vocab_meaning_lbl.setText(f"தமிழ் பொருள்: {card['tamil_meaning']}")
            self.vocab_example_lbl.setText(
                f"<b>Example:</b> {card['example_en']}<br><b>தமிழ்:</b> {card['example_ta']}"
            )
            self.vocab_exhaust_lbl.setText("")
            self.btn_vocab_finished.setEnabled(True)
            self.btn_vocab_known.setEnabled(True)
        elif nxt["status"] == "stage_exhausted":
            self.active_vocab_card = None
            self.vocab_word_lbl.setText("இந்த நிலையின் வார்த்தைகள் முடிந்தன")
            self.vocab_exhaust_lbl.setText(
                f"'{nxt['exhausted_stage']}' நிலையில் புதிய வார்த்தைகள் இல்லை. கீழே 'மற்ற நிலை வார்த்தைகளைத் திற' அழுத்தலாம்."
            )
            self.btn_vocab_finished.setEnabled(False)
            self.btn_vocab_known.setEnabled(False)
        else:
            self.active_vocab_card = None
            self.vocab_word_lbl.setText("வங்கி வார்த்தைகள் அனைத்தும் முடிந்தன")
            self.vocab_exhaust_lbl.setText(
                f"மொத்த {stats.total_bank} வார்த்தைகளில் 0 புதிய வார்த்தைகள் மீதமுள்ளன. திருப்புதல் செய்யலாம் அல்லது புதிய free JSON pack import செய்யலாம்."
            )
            self.btn_vocab_finished.setEnabled(False)
            self.btn_vocab_known.setEnabled(False)

    def _speak_active_vocab(self) -> None:
        if not self.active_vocab_card:
            return
        c = self.active_vocab_card
        segs = [
            ("en", c["pronunciation_text"]),
            ("ta", c["tamil_meaning"]),
            ("en", c["example_en"]),
            ("ta", c["example_ta"]),
        ]
        self._last_narration_segments = segs
        self.avatar_widget.set_turn_state(speaking=True, listening=False)
        self.speech.speak_async(
            segs,
            slow=False,
            lip_cb=self.lip_level_signal.emit,
            done_cb=self.speech_done_signal.emit,
        )

    def _vocab_finished_studying(self) -> None:
        if not self.active_vocab_card:
            return
        self.db.mark_word_finished(self.active_vocab_card["id"], local_today_str())
        self._refresh_vocab_screen()

    def _vocab_already_known(self) -> None:
        if not self.active_vocab_card:
            return
        self.db.mark_word_already_known(self.active_vocab_card["id"])
        self._refresh_vocab_screen()

    def _enable_other_vocab_stages(self) -> None:
        self.allow_other_vocab_stages = True
        self._refresh_vocab_screen()

    def _import_vocab_pack_file(self) -> None:
        fname, _ = QFileDialog.getOpenFileName(self, "Import Free Vocabulary Pack", "", "JSON Files (*.json)")
        if not fname:
            return
        try:
            data = json.loads(Path(fname).read_text(encoding="utf-8"))
            res = self.db.import_vocabulary_pack(data)
            QMessageBox.information(
                self,
                "Pack Imported",
                f"Inserted: {res['inserted']}, Updated: {res['updated']}, Deduplicated: {res['deduplicated']}",
            )
            self._refresh_vocab_screen()
        except Exception as exc:
            QMessageBox.warning(self, "Import Error", str(exc))

    # ------------------------------------------------------------------
    # Date-Wise Revision (Forgotten words prioritized first)
    # ------------------------------------------------------------------
    def _build_revision_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        title = QLabel("திருப்புதல் · Date-Wise Vocabulary Revision")
        title.setObjectName("HeaderTitle")
        lay.addWidget(title)

        top_row = QHBoxLayout()
        self.rev_date_combo = QComboBox()
        self.rev_date_combo.currentIndexChanged.connect(self._load_revision_for_selected_date)
        self.rev_count_lbl = QLabel()
        top_row.addWidget(QLabel("தேதி:"))
        top_row.addWidget(self.rev_date_combo)
        top_row.addWidget(self.rev_count_lbl, 1)
        lay.addLayout(top_row)

        card = StyledCard()
        c_lay = QVBoxLayout(card)
        self.rev_word_lbl = QLabel()
        self.rev_word_lbl.setFont(QFont("Segoe UI", 22, QFont.Weight.Bold))
        self.rev_reveal_lbl = QLabel()
        self.rev_reveal_lbl.setWordWrap(True)

        btn_reveal = QPushButton("பொருள் & எடுத்துக்காட்டு காட்டு (Reveal)")
        btn_reveal.setObjectName("SecondaryBtn")
        btn_reveal.clicked.connect(lambda: self.rev_reveal_lbl.setVisible(True))

        btn_hear_rev = QPushButton("🔊 உச்சரிப்பு கேள்")
        btn_hear_rev.setObjectName("SecondaryBtn")
        btn_hear_rev.clicked.connect(self._speak_revision_word)

        grade_row = QHBoxLayout()
        btn_forgot = QPushButton("மறந்துவிட்டேன் (Forgotten — Priority)")
        btn_forgot.setObjectName("DangerBtn")
        btn_remember = QPushButton("நினைவில் உள்ளது (Remembered)")
        btn_forgot.clicked.connect(lambda: self._grade_revision(False))
        btn_remember.clicked.connect(lambda: self._grade_revision(True))
        grade_row.addWidget(btn_forgot)
        grade_row.addWidget(btn_remember, 1)

        c_lay.addWidget(self.rev_word_lbl)
        c_lay.addWidget(btn_reveal)
        c_lay.addWidget(self.rev_reveal_lbl)
        c_lay.addWidget(btn_hear_rev)
        c_lay.addLayout(grade_row)
        lay.addWidget(card)
        lay.addStretch(1)
        return w

    def _refresh_revision_screen(self) -> None:
        self.rev_date_combo.blockSignals(True)
        self.rev_date_combo.clear()
        self.rev_date_combo.addItem("நிலுவையில் உள்ளவை (Due Today — Forgotten First)", "DUE")
        for d in self.db.get_revision_dates():
            self.rev_date_combo.addItem(
                f"{d['study_date']} ({d['word_count']} வார்த்தைகள் · மறந்தவை: {d['forgotten_count']})",
                d["study_date"],
            )
        self.rev_date_combo.blockSignals(False)
        self._load_revision_for_selected_date()

    def _load_revision_for_selected_date(self) -> None:
        val = self.rev_date_combo.currentData()
        if val == "DUE" or not val:
            self.active_revision_cards = self.db.get_revision_cards(due_only=True)
        else:
            self.active_revision_cards = self.db.get_revision_cards(study_date=str(val), due_only=False)
        self.active_revision_index = 0
        self._render_revision_card()

    def _render_revision_card(self) -> None:
        total = len(self.active_revision_cards)
        if total == 0:
            self.rev_count_lbl.setText("இப்பகுதியில் திருப்புதல் வார்த்தைகள் இல்லை.")
            self.rev_word_lbl.setText("முடிந்தது! (All caught up)")
            self.rev_reveal_lbl.setText("")
            return
        idx = self.active_revision_index % total
        c = self.active_revision_cards[idx]
        self.rev_count_lbl.setText(
            f"திருப்புதல் {idx + 1} / {total} (மறந்த எண்ணிக்கை: {c['forgotten_count']})"
        )
        self.rev_word_lbl.setText(c["word"])
        self.rev_reveal_lbl.setText(
            f"<b>தமிழ் பொருள்:</b> {c['tamil_meaning']}<br>"
            f"<b>Example:</b> {c['example_en']}<br><b>தமிழ்:</b> {c['example_ta']}"
        )
        self.rev_reveal_lbl.setVisible(False)

    def _speak_revision_word(self) -> None:
        if not self.active_revision_cards:
            return
        c = self.active_revision_cards[self.active_revision_index % len(self.active_revision_cards)]
        self.speech.speak_async(
            [("en", c["pronunciation_text"]), ("ta", c["tamil_meaning"]), ("en", c["example_en"])],
            lip_cb=self.lip_level_signal.emit,
            done_cb=self.speech_done_signal.emit,
        )

    def _grade_revision(self, remembered: bool) -> None:
        if not self.active_revision_cards:
            return
        idx = self.active_revision_index % len(self.active_revision_cards)
        c = self.active_revision_cards[idx]
        self.db.record_revision_attempt(c["id"], remembered=remembered)
        self.active_revision_index += 1
        if self.active_revision_index >= len(self.active_revision_cards):
            self._load_revision_for_selected_date()
        else:
            self._render_revision_card()

    # ------------------------------------------------------------------
    # My Mistakes
    # ------------------------------------------------------------------
    def _build_mistakes_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        title = QLabel("என் தவறுகள் · My Mistakes & Tamil Corrections")
        title.setObjectName("HeaderTitle")
        lay.addWidget(title)
        self.mistakes_list = QListWidget()
        lay.addWidget(self.mistakes_list, 1)
        return w

    def _refresh_mistakes(self) -> None:
        self.mistakes_list.clear()
        for m in self.db.get_mistakes():
            self.mistakes_list.addItem(
                f"[{m.get('topic_id','')}] {m.get('topic_title','')} — பதில்: '{m.get('user_response','')}' "
                f"→ திருத்தம்: {m.get('tamil_correction','')}"
            )

    # ------------------------------------------------------------------
    # Avatar Customisation (Preview before Confirmation + Lightweight Mode)
    # ------------------------------------------------------------------
    def _build_avatar_page(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        title = QLabel("3D அவதார் வடிவமைப்பு · Avatar Studio")
        title.setObjectName("HeaderTitle")
        lay.addWidget(title)

        card = StyledCard()
        form = QFormLayout(card)
        cfg = self.db.get_avatar_config()

        self.av_outfit = QComboBox()
        self.av_outfit.addItems(OUTFIT_STYLES)
        self.av_outfit.setCurrentText(cfg["outfit"])

        self.av_color = QComboBox()
        self.av_color.addItems(list(OUTFIT_PALETTES.keys()))
        self.av_color.setCurrentText(cfg["color"])

        self.av_hair = QComboBox()
        self.av_hair.addItems(HAIRSTYLES)
        self.av_hair.setCurrentText(cfg["hairstyle"])

        self.av_glasses = QComboBox()
        self.av_glasses.addItems(GLASSES_STYLES)
        self.av_glasses.setCurrentText(cfg["glasses"])

        self.av_acc = QComboBox()
        self.av_acc.addItems(ACCESSORY_STYLES)
        self.av_acc.setCurrentText(cfg["accessory"])

        self.av_lightweight = QCheckBox("Lightweight Display Mode (குறைந்த CPU/RAM பயன்பாடு)")
        self.av_lightweight.setChecked(cfg.get("display_mode") == "lightweight")

        for widget in (self.av_outfit, self.av_color, self.av_hair, self.av_glasses, self.av_acc):
            widget.currentIndexChanged.connect(self._preview_avatar)
        self.av_lightweight.toggled.connect(self._preview_avatar)

        form.addRow("உடை (Outfit):", self.av_outfit)
        form.addRow("நிறம் (Colour):", self.av_color)
        form.addRow("சிகை அலங்காரம் (Hairstyle):", self.av_hair)
        form.addRow("கண்ணாடி (Glasses):", self.av_glasses)
        form.addRow("அணிகலன் (Accessory):", self.av_acc)
        form.addRow("காட்சி முறை:", self.av_lightweight)

        btn_row = QHBoxLayout()
        btn_save = QPushButton("உறுதி செய்து சேமி · Confirm & Save")
        btn_reset = QPushButton("சேமித்ததை மீட்டெடு (Revert)")
        btn_reset.setObjectName("SecondaryBtn")
        btn_save.clicked.connect(self._save_avatar)
        btn_reset.clicked.connect(self._revert_avatar)
        btn_row.addWidget(btn_save)
        btn_row.addWidget(btn_reset)

        lay.addWidget(card)
        lay.addLayout(btn_row)
        lay.addStretch(1)
        return w

    def _current_avatar_form_dict(self) -> dict[str, Any]:
        return {
            "outfit": self.av_outfit.currentText(),
            "color": self.av_color.currentText(),
            "hairstyle": self.av_hair.currentText(),
            "glasses": self.av_glasses.currentText(),
            "accessory": self.av_acc.currentText(),
            "display_mode": "lightweight" if self.av_lightweight.isChecked() else "normal",
        }

    def _preview_avatar(self) -> None:
        self.avatar_widget.set_avatar_config(self._current_avatar_form_dict())

    def _save_avatar(self) -> None:
        cfg = self._current_avatar_form_dict()
        self.db.save_avatar_config(cfg)
        self.avatar_widget.set_avatar_config(cfg)
        QMessageBox.information(self, "Avatar Saved", "உங்கள் 3D அவதார் விருப்பங்கள் சேமிக்கப்பட்டன.")

    def _revert_avatar(self) -> None:
        cfg = self.db.get_avatar_config()
        self.av_outfit.setCurrentText(cfg["outfit"])
        self.av_color.setCurrentText(cfg["color"])
        self.av_hair.setCurrentText(cfg["hairstyle"])
        self.av_glasses.setCurrentText(cfg["glasses"])
        self.av_acc.setCurrentText(cfg["accessory"])
        self.av_lightweight.setChecked(cfg.get("display_mode") == "lightweight")
        self.avatar_widget.set_avatar_config(cfg)

    # ------------------------------------------------------------------
    # Settings, First-Run ₹0 Downloads, Privacy, & Backup/Restore
    # ------------------------------------------------------------------
    def _build_settings_page(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        w = QWidget()
        lay = QVBoxLayout(w)

        title = QLabel("அமைப்புகள், Offline Models & Backup")
        title.setObjectName("HeaderTitle")
        lay.addWidget(title)

        # Storage & Models
        mod_group = QGroupBox("Offline Models & Voice Packs (₹0 Open-Source — Choose D: Drive to Save Space)")
        mg_lay = QVBoxLayout(mod_group)
        self.storage_lbl = QLabel()
        self.storage_lbl.setWordWrap(True)
        btn_change_dir = QPushButton("Models சேமிக்கும் Folder மாற்று (e.g. D:\\EnglishLearningAssets)")
        btn_change_dir.setObjectName("SecondaryBtn")
        btn_change_dir.clicked.connect(self._choose_assets_dir)

        self.assets_list = QListWidget()
        btn_dl_selected = QPushButton("தேர்ந்தெடுத்த Model/Voice பதிவிறக்கு / Retry")
        btn_dl_selected.clicked.connect(self._download_selected_asset)
        mg_lay.addWidget(self.storage_lbl)
        mg_lay.addWidget(btn_change_dir)
        mg_lay.addWidget(self.assets_list)
        mg_lay.addWidget(btn_dl_selected)
        lay.addWidget(mod_group)

        # Privacy & Cloud Mode
        priv_group = QGroupBox("Privacy, Recording & Cloud Teacher Mode (Mandatory ₹0)")
        pg_lay = QVBoxLayout(priv_group)
        self.chk_rec_consent = QCheckBox("என் குரல் பதிவுகளை உள்ளூரில் சேமிக்க அனுமதி (Off by default)")
        self.chk_rec_consent.toggled.connect(lambda c: self.db.set_recording_consent(c))
        self.chk_free_cloud = QCheckBox(
            "Free Cloud Teacher Mode (இயக்கினால் தற்போதைய கேள்வி உரை மட்டும் அனுப்பப்படும்; ஆடியோ & வரலாறு செல்லாது)"
        )
        self.chk_free_cloud.toggled.connect(self._toggle_cloud_mode)
        pg_lay.addWidget(self.chk_rec_consent)
        pg_lay.addWidget(self.chk_free_cloud)
        lay.addWidget(priv_group)

        # Backup & Restore + Uninstall Guide
        bak_group = QGroupBox("Backup, Restore & Uninstall Guide")
        bg_lay = QVBoxLayout(bak_group)
        row = QHBoxLayout()
        btn_export = QPushButton("Backup Export (.zip)")
        btn_restore = QPushButton("Backup Restore (.zip)")
        btn_restore.setObjectName("SecondaryBtn")
        btn_export.clicked.connect(self._export_backup)
        btn_restore.clicked.connect(self._restore_backup)
        row.addWidget(btn_export)
        row.addWidget(btn_restore)
        bg_lay.addLayout(row)
        bg_lay.addWidget(
            QLabel(
                "Uninstall (தமிழ் வழிகாட்டி): Windows Settings → Apps → Installed apps → Tamil First English Learning → Uninstall. "
                "இயல்பாக உங்கள் முன்னேற்றம் & downloaded models பாதுகாக்கப்படும்."
            )
        )
        lay.addWidget(bak_group)

        scroll.setWidget(w)
        return scroll

    def _refresh_settings(self) -> None:
        rep = self.setup_mgr.get_storage_report()
        self.storage_lbl.setText(
            f"<b>Assets Folder:</b> {rep['assets_dir']}<br>"
            f"<b>Free Space:</b> {rep['free_gb']} GB ({rep['free_mb']} MB) · "
            f"<b>Installed Assets:</b> {rep['installed_assets_mb']} MB"
        )
        self.assets_list.clear()
        for row in self.setup_mgr.list_assets_status():
            status = f"Installed ({row['actual_mb']} MB)" if row["installed"] else f"Not installed (~{row['estimated_mb']} MB)"
            item = QListWidgetItem(f"{row['title']} [{row['license']}] — {status}")
            item.setData(Qt.ItemDataRole.UserRole, row["asset_id"])
            self.assets_list.addItem(item)

        self.chk_rec_consent.setChecked(self.db.get_recording_consent())
        self.chk_free_cloud.setChecked(self.db.get_cloud_mode() == CLOUD_MODE_FREE_PUBLIC)

    def _choose_assets_dir(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Choose Folder for Offline Models & Packs")
        if folder:
            self.paths.save_assets_dir_preference(Path(folder))
            self._refresh_settings()

    def _download_selected_asset(self) -> None:
        item = self.assets_list.currentItem()
        if item is None:
            return
        aid = item.data(Qt.ItemDataRole.UserRole)
        try:
            dest = self.setup_mgr.install_asset(aid)
            QMessageBox.information(self, "Download Complete", f"Installed successfully at:\n{dest}")
            self._refresh_settings()
        except Exception as exc:
            QMessageBox.warning(self, "Download / Setup Notice", str(exc))

    def _toggle_cloud_mode(self, enabled: bool) -> None:
        self.db.set_cloud_mode(CLOUD_MODE_FREE_PUBLIC if enabled else CLOUD_MODE_LOCAL_ONLY)

    def _export_backup(self) -> None:
        fname, _ = QFileDialog.getSaveFileName(
            self, "Export Learning Backup", str(self.paths.backups_dir / "english_learning_backup.zip"), "Zip (*.zip)"
        )
        if fname:
            out = self.db.export_backup(Path(fname))
            QMessageBox.information(self, "Backup Saved", f"காப்புப்பிரதி சேமிக்கப்பட்டது:\n{out}")

    def _restore_backup(self) -> None:
        fname, _ = QFileDialog.getOpenFileName(self, "Restore Learning Backup", "", "Zip (*.zip)")
        if fname:
            try:
                self.db.restore_backup(Path(fname))
                QMessageBox.information(self, "Restored", "முன்னேற்றம் மற்றும் அமைப்புகள் மீட்டெடுக்கப்பட்டன.")
                self._refresh_home()
            except Exception as exc:
                QMessageBox.warning(self, "Restore Failed", str(exc))

    # ------------------------------------------------------------------
    # Thread-safe UI Signal Slots & Clean Shutdown
    # ------------------------------------------------------------------
    def _on_lip_level(self, level: float) -> None:
        self.avatar_widget.set_lip_level(level)

    def _on_mic_level(self, level: float) -> None:
        self.mic_indicator.set_state(self._mic_recording, level)

    def _on_speech_done(self) -> None:
        self.avatar_widget.set_turn_state(speaking=False, listening=False)

    def closeEvent(self, event) -> None:  # noqa: ARG002
        self.speech.shutdown()
        super().closeEvent(event)
