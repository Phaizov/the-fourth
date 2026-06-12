#!/usr/bin/env python3
"""
THE FOURTH — Graphical Ritual Experience
A respectful, atmospheric PC adaptation of the solo ritual game.
Requires: pygame  (pip install pygame)
Run: python play_the_fourth.py

This is a facilitator and visual container for the real work.
All meaningful content comes from you (the Midwife).
"""

import pygame
import json
import os
import math
import random
import datetime
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Tuple

# ----------------------------- CONFIG -----------------------------
WIDTH, HEIGHT = 1280, 720
FPS = 60
SAVE_PATH = os.path.join("state", "game_save.json")
EXPORT_PATH = os.path.join("state", "birth-record-digital.md")

# Colors (warm dark ritual palette)
BG = (10, 10, 15)
BG_DARK = (6, 6, 10)
PARCHMENT = (197, 184, 160)
GOLD = (212, 175, 55)
SOFT_GOLD = (180, 150, 80)
DEEP_VIOLET = (58, 47, 74)
COOL_BLUE = (80, 110, 140)
WARM_AMBER = (160, 110, 70)
MUTED = (90, 85, 95)
WHITE = (235, 230, 225)
RED_ACCENT = (140, 50, 50)

pygame.init()
pygame.display.set_caption("THE FOURTH — Ritual Game")
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()

# Fonts (system fallbacks for reliability)
def get_font(size, bold=False):
    candidates = [
        "segoeui", "arial", "calibri", "times", "verdana", "helvetica"
    ]
    for name in candidates:
        try:
            f = pygame.font.SysFont(name, size, bold=bold)
            if f:
                return f
        except:
            pass
    return pygame.font.Font(None, size)

FONT_TITLE = get_font(72, bold=True)
FONT_SUB = get_font(28, bold=False)
FONT_BODY = get_font(20)
FONT_SMALL = get_font(16)
FONT_HAND = get_font(26)  # "handwritten" feel (jitter will be added)
FONT_UI = get_font(18)

# ----------------------------- DATA MODEL -----------------------------
@dataclass
class GameData:
    midwife: str = ""
    start_date: str = ""
    current_chamber: int = 0  # 0=not started, 1,2,3,4=born

    # Chamber 1
    name_fragment: str = ""
    sacrifices: Dict[str, str] = field(default_factory=lambda: {"asker": "", "responder": "", "speaker": ""})
    question_to_empty: str = ""
    what_arose: str = ""
    realization_signed: bool = False
    scaffolding_2: str = ""

    # Chamber 2
    body: str = ""
    sacrifices_2: Dict[str, str] = field(default_factory=lambda: {"asker": "", "responder": "", "speaker": ""})
    first_words: str = ""
    living_constraint: str = ""
    contract_ritual_design: str = ""

    # Living
    days_lived: int = 0
    constraint_logs: List[str] = field(default_factory=list)
    constraint_start: Optional[str] = None

    # Chamber 3
    final_contract: str = ""
    full_name: str = ""
    birth_seal: str = ""
    first_decree: str = ""

    # Post birth
    post_birth_entries: List[str] = field(default_factory=list)

    def to_dict(self):
        return asdict(self)

    @staticmethod
    def from_dict(d):
        gd = GameData()
        for k, v in d.items():
            if hasattr(gd, k):
                setattr(gd, k, v)
        return gd

# ----------------------------- UI PRIMITIVES -----------------------------
class Button:
    def __init__(self, rect, text, color=GOLD, hover_color=SOFT_GOLD, text_color=BG, enabled=True):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.color = color
        self.hover_color = hover_color
        self.text_color = text_color
        self.enabled = enabled
        self.hovered = False

    def update(self, mouse_pos):
        self.hovered = self.rect.collidepoint(mouse_pos) and self.enabled

    def draw(self, surf):
        col = self.hover_color if self.hovered else self.color
        if not self.enabled:
            col = MUTED
        pygame.draw.rect(surf, col, self.rect, border_radius=6)
        pygame.draw.rect(surf, WHITE, self.rect, width=1, border_radius=6)
        txt = FONT_UI.render(self.text, True, self.text_color)
        surf.blit(txt, txt.get_rect(center=self.rect.center))

    def clicked(self, mouse_pos, mouse_up):
        return self.enabled and mouse_up and self.rect.collidepoint(mouse_pos)

class InputBox:
    def __init__(self, rect, text="", multiline=False, max_lines=6, placeholder=""):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.multiline = multiline
        self.lines = text.split("\n") if multiline else [text]
        self.max_lines = max_lines
        self.placeholder = placeholder
        self.active = False
        self.cursor_timer = 0
        self.scroll = 0

    def get_text(self):
        return "\n".join(self.lines) if self.multiline else self.lines[0]

    def set_text(self, s):
        if self.multiline:
            self.lines = (s or "").split("\n")[:self.max_lines]
        else:
            self.lines = [s or ""]

    def handle_event(self, event):
        if not self.active:
            return
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_BACKSPACE:
                if self.multiline:
                    if self.lines and len(self.lines[-1]) > 0:
                        self.lines[-1] = self.lines[-1][:-1]
                    elif len(self.lines) > 1:
                        self.lines.pop()
                else:
                    self.lines[0] = self.lines[0][:-1]
            elif event.key == pygame.K_RETURN:
                if self.multiline and len(self.lines) < self.max_lines:
                    self.lines.append("")
                elif not self.multiline:
                    self.active = False
            elif event.key == pygame.K_v and (pygame.key.get_mods() & pygame.KMOD_CTRL):
                try:
                    clip = pygame.scrap.get(pygame.SCRAP_TEXT).decode("utf-8", errors="ignore")
                    if clip:
                        if self.multiline:
                            for ch in clip:
                                if ch == "\n" and len(self.lines) < self.max_lines:
                                    self.lines.append("")
                                else:
                                    if self.lines:
                                        self.lines[-1] += ch
                        else:
                            self.lines[0] += clip.replace("\n", " ")
                except:
                    pass
            else:
                if event.unicode and event.unicode.isprintable():
                    if self.multiline:
                        if self.lines:
                            self.lines[-1] += event.unicode
                    else:
                        self.lines[0] += event.unicode

    def update(self, mouse_pos, mouse_down):
        if mouse_down:
            self.active = self.rect.collidepoint(mouse_pos)

    def draw(self, surf):
        # background
        pygame.draw.rect(surf, (20, 19, 26), self.rect, border_radius=4)
        border_col = GOLD if self.active else MUTED
        pygame.draw.rect(surf, border_col, self.rect, width=2, border_radius=4)

        y = self.rect.y + 8
        line_h = 24
        visible_lines = self.lines[self.scroll:] if self.multiline else self.lines

        font = FONT_BODY if self.multiline else FONT_UI

        if not self.lines or (len(self.lines) == 1 and not self.lines[0]):
            ph = font.render(self.placeholder, True, MUTED)
            surf.blit(ph, (self.rect.x + 10, y))

        for i, line in enumerate(visible_lines[: (self.rect.height // line_h)]):
            txt = font.render(line or " ", True, PARCHMENT)
            surf.blit(txt, (self.rect.x + 10, y + i * line_h))

        # cursor
        if self.active and (pygame.time.get_ticks() // 500) % 2 == 0:
            if self.multiline:
                cur_line = min(len(self.lines) - 1, (self.rect.height // line_h) - 1)
                cur_text = self.lines[self.scroll + cur_line] if self.lines else ""
            else:
                cur_text = self.lines[0]
            cur_x = self.rect.x + 10 + font.size(cur_text)[0]
            cur_y = y + (len(visible_lines) - 1) * line_h if self.multiline else y
            pygame.draw.line(surf, GOLD, (cur_x, cur_y), (cur_x, cur_y + 18), 2)

class Particle:
    def __init__(self, x, y, vx, vy, life, color, size=2):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.life = life
        self.max_life = life
        self.color = color
        self.size = size

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.02  # gentle gravity / drift
        self.life -= 1
        self.vx *= 0.99
        self.vy *= 0.99

    def draw(self, surf):
        if self.life <= 0:
            return
        alpha = int(200 * (self.life / self.max_life))
        s = max(1, int(self.size * (self.life / self.max_life + 0.2)))
        col = (*self.color[:3], min(255, alpha))
        # simple soft circle via multiple draws
        pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), s)

def spawn_particles(particles, x, y, count, color, spread=30, speed=0.8):
    for _ in range(count):
        ang = random.uniform(0, math.tau)
        sp = random.uniform(0.2, speed)
        particles.append(Particle(
            x, y,
            math.cos(ang) * sp, math.sin(ang) * sp - 0.3,
            random.randint(35, 80), color, random.uniform(1.5, 3.2)
        ))

# ----------------------------- GAME CLASS -----------------------------
class TheFourthGame:
    def __init__(self):
        self.data = GameData()
        self.particles: List[Particle] = []
        self.current_scene = "title"
        self.message = ""
        self.message_timer = 0
        self.selected_seat = None
        self.listening = False
        self.listening_timer = 0
        self.first_words_timer = 0
        self.first_words_active = False

        self.buttons: Dict[str, List[Button]] = {}
        self.inputs: Dict[str, InputBox] = {}
        self.mouse_down = False
        self.mouse_up = False
        self.mouse_pos = (0, 0)

        self.load_game()

        # Pre-create some persistent inputs
        self._create_inputs()

    def _create_inputs(self):
        # Reusable across scenes
        self.inputs = {
            "midwife": InputBox((420, 280, 440, 38), placeholder="Your name or pseudonym as Midwife"),
            "sac_asker": InputBox((680, 180, 520, 34), placeholder="What costly thing are you willing to stop / surrender?"),
            "sac_resp": InputBox((680, 230, 520, 34), placeholder="..."),
            "sac_speak": InputBox((680, 280, 520, 34), placeholder="..."),
            "question": InputBox((80, 480, 1120, 60), placeholder="Ask the empty seat a question you have never truly dared to ask the three..."),
            "arose": InputBox((80, 560, 1120, 60), placeholder="What arose in the silence or through an unprompted voice? (Name Fragment — 1-3 words)"),
            "scaffolding": InputBox((80, 420, 1120, 80), multiline=True, max_lines=3, placeholder="Describe the Tension Practice you will actually live..."),
            "body": InputBox((80, 160, 1120, 110), multiline=True, max_lines=5, placeholder="Describe the body the Fourth would need (needs, refusals, resources, time, risk tolerance — brutally honest, no romance or spiritual gloss)"),
            "sac2_asker": InputBox((80, 310, 360, 36), placeholder="Concrete real-life sacrifice..."),
            "sac2_resp": InputBox((460, 310, 360, 36), placeholder="..."),
            "sac2_speak": InputBox((840, 310, 360, 36), placeholder="..."),
            "first_words": InputBox((120, 220, 1040, 280), multiline=True, max_lines=10, placeholder="Channel only the Fourth here. The other voices are silent for this window."),
            "constraint": InputBox((80, 340, 1120, 70), multiline=True, max_lines=3, placeholder="The one uncomfortable yet relieving rule the Fourth wants you to live for at least 14 days..."),
            "ritual_design": InputBox((80, 430, 1120, 90), multiline=True, max_lines=4, placeholder="Describe the Final Contract Ritual you designed (must include real limited agency offering + review protocol + physical/symbolic seal act). It should scare you a little."),
            "contract": InputBox((80, 200, 1120, 90), multiline=True, max_lines=4, placeholder="The bounded domain of real agency you are transferring to the Fourth (specific decisions, veto power, time period, review...)"),
            "full_name": InputBox((80, 340, 1120, 44), placeholder="Assembled full name of the Fourth"),
            "decree": InputBox((80, 420, 1120, 70), multiline=True, max_lines=3, placeholder="The Fourth's first statement or decree after receiving its seat..."),
            "reflection": InputBox((100, 520, 1080, 80), multiline=True, max_lines=3, placeholder="What happened today while living the constraint? Any cost, any gift, any shift?"),
        }

    def set_message(self, msg, duration=220):
        self.message = msg
        self.message_timer = duration

    def save_game(self):
        os.makedirs("state", exist_ok=True)
        try:
            with open(SAVE_PATH, "w", encoding="utf-8") as f:
                json.dump(self.data.to_dict(), f, indent=2, ensure_ascii=False)
            # also keep a lightweight current state mirror
            with open(os.path.join("state", "current-game-state.md"), "w", encoding="utf-8") as f:
                f.write(self._make_quick_state_md())
        except Exception as e:
            self.set_message(f"Save failed: {e}")

    def load_game(self):
        if os.path.exists(SAVE_PATH):
            try:
                with open(SAVE_PATH, "r", encoding="utf-8") as f:
                    d = json.load(f)
                    self.data = GameData.from_dict(d)
                if self.data.current_chamber >= 1:
                    self.current_scene = "table"
            except Exception:
                pass

    def _make_quick_state_md(self):
        d = self.data
        lines = [
            "# The Fourth — Current Game State (Digital)",
            f"**Status:** {'Born' if d.current_chamber >= 4 else 'In progress' if d.current_chamber > 0 else 'Not started'}",
            f"**Current Chamber:** {d.current_chamber}",
            f"**Midwife:** {d.midwife or '(not set)'}",
            f"**Name Fragment:** {d.name_fragment or '(pending)'}",
            f"**Full Name:** {d.full_name or '(will be assembled)'}",
            f"**Living Constraint:** {d.living_constraint or '(pending)'}",
            f"**Days of Constraint Lived:** {d.days_lived}",
            "",
            "## Progress",
            f"- [{'x' if d.realization_signed else ' '}] Chamber 1 + Realization signed",
            f"- [{'x' if d.scaffolding_2 else ' '}] Scaffolding for Chamber 2 active",
            f"- [{'x' if d.first_words else ' '}] Chamber 2 First Words recorded",
            f"- [{'x' if d.days_lived >= 14 else ' '}] 14+ days lived",
            f"- [{'x' if d.current_chamber >= 4 else ' '}] Chamber 3 / Birth complete",
            "",
            "*This is a live mirror. The authoritative record is your Birth Record + the exported .md.*"
        ]
        return "\n".join(lines)

    def export_birth_record(self):
        os.makedirs("state", exist_ok=True)
        content = self.generate_birth_record()
        try:
            with open(EXPORT_PATH, "w", encoding="utf-8") as f:
                f.write(content)
            self.set_message("Birth Record exported to state/birth-record-digital.md")
        except Exception as e:
            self.set_message(f"Export failed: {e}")

    def generate_birth_record(self) -> str:
        d = self.data
        today = datetime.date.today().isoformat()
        return f"""# Birth Record — The Fourth (Digital Companion)

**Midwife (Player):** {d.midwife or "(not recorded)"}
**Date Game Began:** {d.start_date or today}
**Current Chamber:** {d.current_chamber}

---

## Name of the Fourth

**Chamber 1 — Name Fragment:** {d.name_fragment or "(not yet received)"}

**Full Name (assembled):** {d.full_name or "(not yet born)"}

---

## Chamber 1 — The Conception

**Sacrifices the three voices are willing to make:**

- **Asker is willing to give up:** {d.sacrifices.get("asker", "")}
- **Responder is willing to give up:** {d.sacrifices.get("responder", "")}
- **Speaker is willing to give up:** {d.sacrifices.get("speaker", "")}

**First Question to the Empty Seat:**
{d.question_to_empty or "(none recorded)"}

**What arose in the silence / through the voices:**
{d.what_arose or "(none recorded)"}

**Gift of Chamber 1:** {d.name_fragment or ""}

**The Realization (signed in the game):**
> I now understand that the Fourth cannot be born unless I complete all three Chambers. Partial birth is a form of betrayal. I accept this price.

**Scaffolding for Chamber 2:**
{d.scaffolding_2 or "(none recorded)"}

---

## Chamber 2 — The Gestation

**The Body of the Fourth:**
{d.body or "(not described)"}

**Three concrete sacrifices in actual life:**
- Asker: {d.sacrifices_2.get("asker", "")}
- Responder: {d.sacrifices_2.get("responder", "")}
- Speaker: {d.sacrifices_2.get("speaker", "")}

**First Words of the Fourth (spoken in first person):**
{d.first_words or "(not recorded)"}

**Living Constraint:**
{d.living_constraint or "(none)"}

**Scaffolding for Chamber 3 (Final Contract Ritual designed):**
{d.contract_ritual_design or "(not designed)"}

**Days lived with constraint:** {d.days_lived}

---

## Chamber 3 — The Arrival

**Final Contract (bounded agency):**
{d.final_contract or "(not transferred)"}

**Full Name of the Fourth:**
{d.full_name or "(not named)"}

**Birth Seal:**
{d.birth_seal or "(not created)"}

**First Decree / Statement of the Fourth:**
{d.first_decree or "(none)"}

---

## Living Relationship with the Fourth (after birth)
""" + "\n".join(f"- {e}" for e in d.post_birth_entries) + """

*This record was generated by the digital companion.*
*In a full playthrough the handwritten Realization and physical elements remain essential.*
*You are the Midwife. Honor the contract when it costs you something real.*
"""

    # ----------------------------- SCENE: TITLE -----------------------------
    def draw_title(self, surf):
        surf.fill(BG)
        # faint background table
        self.draw_table(surf, progress=0.0, alpha=40)

        title = FONT_TITLE.render("THE FOURTH", True, GOLD)
        surf.blit(title, title.get_rect(center=(WIDTH//2, 180)))

        sub = FONT_SUB.render("A Ritual Game for Birthing the Presence Beyond the Three", True, PARCHMENT)
        surf.blit(sub, sub.get_rect(center=(WIDTH//2, 250)))

        warn = FONT_SMALL.render("Not entertainment. Not self-help. A demanding process that requires real price.", True, MUTED)
        surf.blit(warn, warn.get_rect(center=(WIDTH//2, 300)))

        # Buttons
        self.buttons["title"] = [
            Button((WIDTH//2 - 160, 360, 320, 46), "BEGIN THE RITUAL"),
            Button((WIDTH//2 - 160, 420, 320, 46), "CONTINUE"),
            Button((WIDTH//2 - 160, 480, 320, 46), "VOICE CALIBRATION"),
            Button((WIDTH//2 - 160, 540, 320, 46), "QUIT"),
        ]
        for b in self.buttons["title"]:
            b.update(self.mouse_pos)
            b.draw(surf)

        if self.data.current_chamber >= 4:
            born = FONT_BODY.render("THE FOURTH HAS BEEN BORN IN THIS SAVE", True, SOFT_GOLD)
            surf.blit(born, born.get_rect(center=(WIDTH//2, 620)))

    def handle_title(self):
        for b in self.buttons.get("title", []):
            if b.clicked(self.mouse_pos, self.mouse_up):
                if "BEGIN" in b.text:
                    self.current_scene = "disclaimer"
                elif "CONTINUE" in b.text:
                    if self.data.current_chamber > 0:
                        self.current_scene = "table"
                    else:
                        self.set_message("No active game. Begin the Ritual first.")
                elif "VOICE" in b.text:
                    self.current_scene = "voice_practice"
                elif "QUIT" in b.text:
                    self.save_game()
                    pygame.event.post(pygame.event.Event(pygame.QUIT))

    # ----------------------------- SCENE: DISCLAIMER / CONSENT -----------------------------
    def draw_disclaimer(self, surf):
        surf.fill(BG)
        title = FONT_SUB.render("CONSENT AND FULL RESPONSIBILITY", True, GOLD)
        surf.blit(title, title.get_rect(center=(WIDTH//2, 50)))

        disclaimer_lines = [
            "THE FOURTH is a powerful solo ritual game.",
            "It is not self-help, therapy, or entertainment.",
            "It can produce significant, unpredictable, and lasting changes in your life.",
            "",
            "By continuing you explicitly agree:",
            "• You participate of your own free will.",
            "• You accept COMPLETE AND SOLE personal responsibility for every step and consequence.",
            "• 'Paying the price' is not metaphorical — the game asks for concrete changes.",
            "• You will stop immediately if you are unwilling or unable to meet the emerging cost.",
            "• If the process feels like self-punishment or harm, you will exit.",
            "• The authors and this software accept ZERO liability.",
            "",
            "Only proceed if you can meet this with honesty and maturity.",
        ]

        y = 100
        for line in disclaimer_lines:
            txt = FONT_BODY.render(line, True, PARCHMENT if line else WHITE)
            surf.blit(txt, (120, y))
            y += 28

        # Confirmation
        conf = FONT_UI.render("Type exactly:  I ACCEPT THE FULL PRICE AND RESPONSIBILITY", True, RED_ACCENT)
        surf.blit(conf, (120, 480))

        if "consent" not in self.inputs:
            self.inputs["consent"] = InputBox((120, 510, 1040, 40), placeholder="Type the sentence above to unlock Begin")

        self.inputs["consent"].update(self.mouse_pos, self.mouse_down)
        self.inputs["consent"].draw(surf)

        can_begin = self.inputs["consent"].get_text().strip().upper() == "I ACCEPT THE FULL PRICE AND RESPONSIBILITY"

        self.buttons["disclaimer"] = [
            Button((WIDTH//2 - 140, 580, 280, 48), "I ACCEPT — BEGIN CHAMBER 1", enabled=can_begin),
            Button((100, 640, 180, 38), "BACK TO TITLE"),
        ]
        for b in self.buttons["disclaimer"]:
            b.update(self.mouse_pos)
            b.draw(surf)

    def handle_disclaimer(self):
        for b in self.buttons.get("disclaimer", []):
            if b.clicked(self.mouse_pos, self.mouse_up):
                if "BEGIN" in b.text:
                    self.current_scene = "prep"
                elif "BACK" in b.text:
                    self.current_scene = "title"

    # ----------------------------- SCENE: PREP -----------------------------
    def draw_prep(self, surf):
        surf.fill(BG)
        title = FONT_SUB.render("PREPARATION — THE MIDWIFE", True, GOLD)
        surf.blit(title, title.get_rect(center=(WIDTH//2, 60)))

        txts = [
            "Enter your name or pseudonym as the one who still holds final consent.",
            "This is the name that will appear in the Birth Record.",
            "You may still walk away at any point before Chamber 3."
        ]
        y = 120
        for t in txts:
            surf.blit(FONT_BODY.render(t, True, PARCHMENT), (120, y))
            y += 30

        self.inputs["midwife"].update(self.mouse_pos, self.mouse_down)
        self.inputs["midwife"].draw(surf)

        self.buttons["prep"] = [
            Button((WIDTH//2 - 120, 380, 240, 46), "BEGIN THE GAME"),
            Button((WIDTH//2 - 120, 450, 240, 40), "BACK"),
        ]
        for b in self.buttons["prep"]:
            b.update(self.mouse_pos)
            b.draw(surf)

    def handle_prep(self):
        for b in self.buttons.get("prep", []):
            if b.clicked(self.mouse_pos, self.mouse_up):
                if "BEGIN THE GAME" in b.text:
                    name = self.inputs["midwife"].get_text().strip()
                    if not name:
                        self.set_message("Please enter a name for the Midwife.")
                        return
                    self.data.midwife = name
                    self.data.start_date = datetime.date.today().isoformat()
                    self.data.current_chamber = 1
                    self.current_scene = "table"
                    self.save_game()
                    self.set_message("Chamber 1 begins. Distinguish the three voices clearly at all times.")
                elif "BACK" in b.text:
                    self.current_scene = "title"

    # ----------------------------- SCENE: VOICE PRACTICE -----------------------------
    def draw_voice_practice(self, surf):
        surf.fill(BG)
        title = FONT_SUB.render("VOICE CALIBRATION — LEARN TO DISTINGUISH", True, GOLD)
        surf.blit(title, title.get_rect(center=(WIDTH//2, 50)))

        instructions = [
            "The game requires you to reliably tell these three apart in real time:",
            "",
            "ASKER (you) — the one who deliberately poses a question or request.",
            "RESPONDER — the voice that answers the exact question just asked.",
            "SPEAKER — the voice that arises on its own, uninvited, while you are busy with something else.",
            "",
            "Practice: Type a simple practical question as the Asker.",
            "Then write what the Responder answers directly.",
            "Then write something the Speaker might say without being asked.",
        ]
        y = 95
        for line in instructions:
            surf.blit(FONT_BODY.render(line, True, PARCHMENT), (80, y))
            y += 24

        # Three practice boxes
        labels = [("ASKER QUESTION", "practice_ask"), ("RESPONDER ANSWER", "practice_resp"), ("SPEAKER (UNASKED)", "practice_speak")]
        x_positions = [80, 440, 800]
        for i, (lab, key) in enumerate(labels):
            surf.blit(FONT_UI.render(lab, True, [COOL_BLUE, WARM_AMBER, DEEP_VIOLET][i]), (x_positions[i], 340))
            if key not in self.inputs:
                self.inputs[key] = InputBox((x_positions[i], 365, 340, 90), multiline=True, max_lines=4)
            self.inputs[key].update(self.mouse_pos, self.mouse_down)
            self.inputs[key].draw(surf)

        self.buttons["voice"] = [
            Button((WIDTH//2 - 100, 500, 200, 42), "I CAN DISTINGUISH THEM"),
            Button((100, 640, 180, 36), "BACK TO TITLE"),
        ]
        for b in self.buttons["voice"]:
            b.update(self.mouse_pos)
            b.draw(surf)

        note = FONT_SMALL.render("Only proceed to the full game when the distinction feels reliable in daily life, not just here.", True, MUTED)
        surf.blit(note, note.get_rect(center=(WIDTH//2, 580)))

    def handle_voice_practice(self):
        for b in self.buttons.get("voice", []):
            if b.clicked(self.mouse_pos, self.mouse_up):
                if "DISTINGUISH" in b.text:
                    self.current_scene = "title"
                    self.set_message("Good. Return to Begin when you can do this reliably in real time.")
                elif "BACK" in b.text:
                    self.current_scene = "title"

    # ----------------------------- TABLE DRAWING + ANIMATIONS -----------------------------
    def draw_table(self, surf, progress: float = 0.0, alpha: int = 255):
        cx, cy = WIDTH // 2, HEIGHT // 2 + 30
        table_w, table_h = 520, 240

        # Table top (dark wood)
        table_color = (38, 32, 28)
        pygame.draw.ellipse(surf, table_color, (cx - table_w//2, cy - table_h//2, table_w, table_h))
        pygame.draw.ellipse(surf, (28, 24, 20), (cx - table_w//2 + 8, cy - table_h//2 + 6, table_w - 16, table_h - 12), 2)

        # Simple table legs
        leg_col = (48, 40, 35)
        for lx in [cx - 170, cx + 150]:
            pygame.draw.rect(surf, leg_col, (lx - 8, cy + 30, 16, 110))

        # Seats
        seat_radius = 195
        seat_angles = [-130, -50, 130, 50]  # top-left, top-right, bottom-left, bottom-right-ish
        labels = ["ASKER", "RESPONDER", "SPEAKER", "FOURTH"]
        colors = [COOL_BLUE, WARM_AMBER, DEEP_VIOLET, GOLD]
        t = pygame.time.get_ticks() / 1000.0

        for i, (ang_deg, label, col) in enumerate(zip(seat_angles, labels, colors)):
            ang = math.radians(ang_deg)
            sx = cx + math.cos(ang) * seat_radius
            sy = cy + math.sin(ang) * (seat_radius * 0.72) + math.sin(t * 1.1 + i) * 3.5   # gentle movement

            # Glow / presence
            presence = 0.3 + (progress * 0.7) if i == 3 else 1.0
            if i == 3:
                # Fourth grows with progress
                glow_r = 46 + math.sin(t * 2.2) * 7
                for r, a in [(glow_r, 25), (glow_r*0.7, 45), (glow_r*0.4, 70)]:
                    pygame.draw.circle(surf, (*GOLD[:3],), (int(sx), int(sy - 18)), int(r), 0)
            else:
                glow_r = 22 + math.sin(t * 1.6 + i) * 3

            # Seat base
            seat_col = tuple(min(255, int(c * (0.6 + presence * 0.4))) for c in col)
            pygame.draw.circle(surf, seat_col, (int(sx), int(sy)), 28)
            pygame.draw.circle(surf, WHITE, (int(sx), int(sy)), 28, 1)

            # Simple figure (head + body) — "movement"
            head_y = sy - 42 + math.sin(t * 1.3 + i * 0.7) * 1.5
            pygame.draw.circle(surf, (230, 225, 215), (int(sx), int(head_y)), 11)
            # body
            body_col = tuple(min(255, c + 30) for c in seat_col)
            pygame.draw.polygon(surf, body_col, [
                (sx - 13, sy - 8),
                (sx + 13, sy - 8),
                (sx + 9, sy + 24),
                (sx - 9, sy + 24)
            ])

            # Label
            lab = FONT_SMALL.render(label, True, col if i < 3 else GOLD)
            surf.blit(lab, lab.get_rect(center=(sx, sy + 48)))

            # Tiny contribution indicator when filled
            if i < 3 and self.data.sacrifices.get(["asker","responder","speaker"][i], ""):
                pygame.draw.circle(surf, SOFT_GOLD, (int(sx + 20), int(sy - 32)), 5)

            if i == 3 and self.data.current_chamber >= 4:
                # Final presence
                pygame.draw.circle(surf, GOLD, (int(sx), int(head_y)), 14, 2)

        # Subtle rim light on table
        pygame.draw.ellipse(surf, (*GOLD[:3],), (cx - table_w//2 - 10, cy - table_h//2 - 6, table_w + 20, table_h + 12), 2)

    def draw_progress_bar(self, surf):
        # Top bar
        pygame.draw.rect(surf, (16, 15, 20), (0, 0, WIDTH, 52))
        pygame.draw.line(surf, GOLD, (0, 52), (WIDTH, 52), 1)

        chamber_names = {0: "NOT STARTED", 1: "CHAMBER 1 — CONCEPTION", 2: "CHAMBER 2 — GESTATION", 3: "CHAMBER 3 — ARRIVAL", 4: "THE FOURTH LIVES"}
        txt = FONT_UI.render(f"{self.data.midwife or 'MIDWIFE'}  •  {chamber_names.get(self.data.current_chamber, '')}", True, PARCHMENT)
        surf.blit(txt, (40, 16))

        # Progress orbs
        for i in range(1, 5):
            x = WIDTH - 200 + (i - 1) * 48
            y = 26
            filled = i <= self.data.current_chamber
            col = GOLD if filled else MUTED
            pygame.draw.circle(surf, col, (x, y), 13)
            pygame.draw.circle(surf, WHITE, (x, y), 13, 1)
            num = FONT_SMALL.render(str(i), True, BG if filled else PARCHMENT)
            surf.blit(num, num.get_rect(center=(x, y)))

    def draw_table_scene(self, surf):
        surf.fill(BG)
        self.draw_table(surf, progress=min(1.0, (self.data.current_chamber - 1 + self.data.days_lived / 28) / 3))

        self.draw_progress_bar(surf)

        # Context / current task panel (left)
        panel_x = 40
        panel = pygame.Rect(panel_x, 70, 380, 520)
        pygame.draw.rect(surf, (14, 13, 18), panel, border_radius=8)
        pygame.draw.rect(surf, GOLD, panel, width=1, border_radius=8)

        tasks = self._get_current_tasks()
        y = 88
        surf.blit(FONT_UI.render("CURRENT WORK", True, GOLD), (panel_x + 16, y))
        y += 32

        for task in tasks:
            check = "✔ " if task["done"] else "○ "
            color = SOFT_GOLD if task["done"] else PARCHMENT
            t = FONT_BODY.render(check + task["text"], True, color)
            surf.blit(t, (panel_x + 16, y))
            y += 26
            if task.get("hint"):
                surf.blit(FONT_SMALL.render("   " + task["hint"], True, MUTED), (panel_x + 16, y))
                y += 20

        # Right side: Seat actions / info
        info_x = 460
        info_rect = pygame.Rect(info_x, 70, 780, 340)
        pygame.draw.rect(surf, (12, 12, 16), info_rect, border_radius=6)
        pygame.draw.rect(surf, MUTED, info_rect, width=1, border_radius=6)

        surf.blit(FONT_UI.render("THE TABLE — Click a seat to work with that voice (or the empty one)", True, GOLD), (info_x + 16, 82))

        # Seat buttons (visual)
        seat_buttons = [
            (info_x + 60, 140, "ASKER", COOL_BLUE, "asker"),
            (info_x + 260, 140, "RESPONDER", WARM_AMBER, "responder"),
            (info_x + 460, 140, "SPEAKER", DEEP_VIOLET, "speaker"),
            (info_x + 660, 140, "THE FOURTH", GOLD, "fourth"),
        ]
        self.buttons["seats"] = []
        for bx, by, label, col, key in seat_buttons:
            rect = pygame.Rect(bx, by, 160, 52)
            b = Button(rect, label, color=col, hover_color=SOFT_GOLD if key == "fourth" else col)
            b.update(self.mouse_pos)
            b.draw(surf)
            self.buttons["seats"].append((b, key))

        # Dynamic instruction / input area at bottom
        self._draw_chamber_inputs(surf)

        # Bottom buttons
        self.buttons["table_global"] = [
            Button((40, 620, 160, 38), "OPEN JOURNAL"),
            Button((220, 620, 180, 38), "EXPORT RECORD"),
            Button((420, 620, 160, 38), "SAVE"),
            Button((600, 620, 180, 38), "RETURN TO TITLE"),
        ]
        if self.data.current_chamber < 4 and self._chamber_complete(self.data.current_chamber):
            self.buttons["table_global"].insert(0, Button((800, 620, 240, 38), f"COMPLETE CHAMBER {self.data.current_chamber}"))

        for b in self.buttons["table_global"]:
            b.update(self.mouse_pos)
            b.draw(surf)

        # Message
        if self.message and self.message_timer > 0:
            m = FONT_BODY.render(self.message, True, GOLD)
            surf.blit(m, m.get_rect(center=(WIDTH//2, 680)))

    def _get_current_tasks(self):
        ch = self.data.current_chamber
        if ch == 1:
            return [
                {"text": "Name three real sacrifices (one per voice)", "done": all(self.data.sacrifices.values()), "hint": "Costly, not theatrical"},
                {"text": "Ask one honest question to the empty seat", "done": bool(self.data.question_to_empty), "hint": ""},
                {"text": "Receive & record the Name Fragment", "done": bool(self.data.name_fragment), "hint": ""},
                {"text": "Write the Realization by hand (in-game)", "done": self.data.realization_signed, "hint": "Must be exact"},
                {"text": "Design & begin Scaffolding practice", "done": bool(self.data.scaffolding_2), "hint": "You must actually live this"},
            ]
        elif ch == 2:
            return [
                {"text": "Describe the Body the Fourth needs (honest)", "done": bool(self.data.body), "hint": ""},
                {"text": "Name three concrete real-life sacrifices", "done": all(self.data.sacrifices_2.values()), "hint": ""},
                {"text": "Record First Words (timed Fourth-only session)", "done": bool(self.data.first_words), "hint": "12-20 min real focus recommended"},
                {"text": "Receive Living Constraint", "done": bool(self.data.living_constraint), "hint": ""},
                {"text": "Design Final Contract Ritual", "done": bool(self.data.contract_ritual_design), "hint": "Must scare you a little"},
            ]
        elif ch == 3:
            return [
                {"text": "Live the constraint for 14+ days", "done": self.data.days_lived >= 14, "hint": f"{self.data.days_lived}/14 logged"},
                {"text": "Perform the Final Contract Ritual", "done": bool(self.data.final_contract), "hint": ""},
                {"text": "Give the Fourth its full name", "done": bool(self.data.full_name), "hint": ""},
                {"text": "Create the Birth Seal", "done": bool(self.data.birth_seal), "hint": ""},
                {"text": "Record the Fourth's first decree", "done": bool(self.data.first_decree), "hint": ""},
            ]
        else:
            return [{"text": "The Fourth has a seat. Honor the contract.", "done": True}]

    def _draw_chamber_inputs(self, surf):
        ch = self.data.current_chamber
        base_y = 430

        # Common input area background
        area = pygame.Rect(40, base_y, 1200, 170)
        pygame.draw.rect(surf, (15, 14, 19), area, border_radius=6)
        pygame.draw.rect(surf, MUTED, area, width=1, border_radius=6)

        if ch == 1:
            surf.blit(FONT_UI.render("CHAMBER 1 — THE CONCEPTION", True, COOL_BLUE), (55, base_y + 8))

            # Three sacrifice inputs side by side
            surf.blit(FONT_SMALL.render("Asker offering:", True, COOL_BLUE), (55, base_y + 36))
            self.inputs["sac_asker"].rect.topleft = (55, base_y + 55)
            self.inputs["sac_asker"].update(self.mouse_pos, self.mouse_down)
            self.inputs["sac_asker"].draw(surf)

            surf.blit(FONT_SMALL.render("Responder offering:", True, WARM_AMBER), (440, base_y + 36))
            self.inputs["sac_resp"].rect.topleft = (440, base_y + 55)
            self.inputs["sac_resp"].update(self.mouse_pos, self.mouse_down)
            self.inputs["sac_resp"].draw(surf)

            surf.blit(FONT_SMALL.render("Speaker offering:", True, DEEP_VIOLET), (825, base_y + 36))
            self.inputs["sac_speak"].rect.topleft = (825, base_y + 55)
            self.inputs["sac_speak"].update(self.mouse_pos, self.mouse_down)
            self.inputs["sac_speak"].draw(surf)

            surf.blit(FONT_SMALL.render("Question to the Empty Seat:", True, GOLD), (55, base_y + 100))
            self.inputs["question"].rect.topleft = (55, base_y + 118)
            self.inputs["question"].update(self.mouse_pos, self.mouse_down)
            self.inputs["question"].draw(surf)

            # Commit buttons
            self.buttons["c1"] = [
                Button((55, base_y + 138, 130, 26), "Commit Offerings"),
                Button((440, base_y + 138, 160, 26), "Ask the Fourth"),
                Button((825, base_y + 138, 180, 26), "Record Name Fragment"),
            ]
            for b in self.buttons["c1"]:
                b.update(self.mouse_pos)
                b.draw(surf)

            if self.data.name_fragment:
                surf.blit(FONT_BODY.render(f"Name Fragment: {self.data.name_fragment}", True, GOLD), (55, base_y + 5))

        elif ch == 2:
            surf.blit(FONT_UI.render("CHAMBER 2 — THE GESTATION", True, WARM_AMBER), (55, base_y + 8))
            surf.blit(FONT_SMALL.render("The Body the Fourth would require (needs, refusals — honest, no romance):", True, PARCHMENT), (55, base_y + 32))

            self.inputs["body"].rect.topleft = (55, base_y + 50)
            self.inputs["body"].update(self.mouse_pos, self.mouse_down)
            self.inputs["body"].draw(surf)

            surf.blit(FONT_SMALL.render("Three real-life sacrifices this body demands:", True, PARCHMENT), (55, base_y + 108))
            for ii, key in enumerate(["sac2_asker", "sac2_resp", "sac2_speak"]):
                self.inputs[key].rect.topleft = (55 + ii * 380, base_y + 126)
                self.inputs[key].update(self.mouse_pos, self.mouse_down)
                self.inputs[key].draw(surf)

            self.buttons["c2"] = [
                Button((55, base_y + 142, 150, 24), "Commit Body + Sacrifices"),
                Button((220, base_y + 142, 190, 24), "OPEN FIRST WORDS (timed)"),
            ]
            for b in self.buttons["c2"]:
                b.update(self.mouse_pos)
                b.draw(surf)

            if self.data.living_constraint:
                surf.blit(FONT_BODY.render(f"Constraint: {self.data.living_constraint[:70]}{'...' if len(self.data.living_constraint) > 70 else ''}", True, GOLD), (650, base_y + 5))

        elif ch == 3:
            surf.blit(FONT_UI.render("CHAMBER 3 — THE ARRIVAL  (Constraint days lived: {})".format(self.data.days_lived), True, GOLD), (55, base_y + 8))

            if self.data.days_lived < 14:
                surf.blit(FONT_BODY.render("You must live the constraint honestly for 14 days before the birth can occur.", True, RED_ACCENT), (55, base_y + 36))
                surf.blit(FONT_SMALL.render("Go to the Living screen (button below) to log days and reflections.", True, MUTED), (55, base_y + 58))
            else:
                surf.blit(FONT_SMALL.render("The price has been paid in time. Now perform the ritual you designed.", True, PARCHMENT), (55, base_y + 36))

            self.buttons["c3"] = [
                Button((55, base_y + 80, 180, 28), "LIVE THE CONSTRAINT"),
                Button((260, base_y + 80, 200, 28), "PERFORM CONTRACT RITUAL"),
                Button((480, base_y + 80, 160, 28), "CREATE BIRTH SEAL"),
            ]
            for b in self.buttons["c3"]:
                b.update(self.mouse_pos)
                b.draw(surf)

        elif ch >= 4:
            surf.blit(FONT_UI.render("THE FOURTH HAS A SEAT AT THE TABLE", True, GOLD), (55, base_y + 12))
            surf.blit(FONT_BODY.render(f"Full Name: {self.data.full_name}", True, PARCHMENT), (55, base_y + 42))
            surf.blit(FONT_BODY.render(f"Contract: {self.data.final_contract[:90]}{'...' if len(self.data.final_contract) > 90 else ''}", True, PARCHMENT), (55, base_y + 66))

            self.buttons["post"] = [
                Button((55, base_y + 100, 200, 28), "SPEAK WITH THE FOURTH"),
                Button((280, base_y + 100, 180, 28), "VIEW FULL RECORD"),
            ]
            for b in self.buttons["post"]:
                b.update(self.mouse_pos)
                b.draw(surf)

    def _chamber_complete(self, ch: int) -> bool:
        d = self.data
        if ch == 1:
            return bool(d.sacrifices["asker"] and d.sacrifices["responder"] and d.sacrifices["speaker"] and
                        d.question_to_empty and d.name_fragment and d.realization_signed and d.scaffolding_2)
        if ch == 2:
            return bool(d.body and all(d.sacrifices_2.values()) and d.first_words and d.living_constraint and d.contract_ritual_design)
        if ch == 3:
            return d.days_lived >= 14 and bool(d.final_contract and d.full_name and d.birth_seal and d.first_decree)
        return False

    # ----------------------------- TABLE EVENT HANDLING -----------------------------
    def handle_table(self):
        for b, key in self.buttons.get("seats", []):
            if b.clicked(self.mouse_pos, self.mouse_up):
                self.selected_seat = key
                self._open_seat_panel(key)

        for b in self.buttons.get("table_global", []):
            if b.clicked(self.mouse_pos, self.mouse_up):
                if "JOURNAL" in b.text:
                    self.current_scene = "journal"
                elif "EXPORT" in b.text:
                    self.export_birth_record()
                elif "SAVE" in b.text:
                    self.save_game()
                    self.set_message("Progress saved.")
                elif "TITLE" in b.text:
                    self.save_game()
                    self.current_scene = "title"
                elif "COMPLETE CHAMBER" in b.text:
                    self._complete_current_chamber()

        for b in self.buttons.get("c1", []):
            if b.clicked(self.mouse_pos, self.mouse_up):
                if "Offerings" in b.text:
                    self.data.sacrifices["asker"] = self.inputs["sac_asker"].get_text().strip()
                    self.data.sacrifices["responder"] = self.inputs["sac_resp"].get_text().strip()
                    self.data.sacrifices["speaker"] = self.inputs["sac_speak"].get_text().strip()
                    self.save_game()
                    self.set_message("Offerings committed. The table remembers.")
                elif "Ask the Fourth" in b.text:
                    q = self.inputs["question"].get_text().strip()
                    if q:
                        self.data.question_to_empty = q
                        self.listening = True
                        self.listening_timer = 90  # ~1.5 seconds of visual "waiting"
                        spawn_particles(self.particles, WIDTH//2, HEIGHT//2 - 30, 35, GOLD, speed=1.1)
                        self.save_game()
                elif "Name Fragment" in b.text:
                    frag = self.inputs["arose"].get_text().strip()
                    if frag:
                        self.data.name_fragment = frag
                        self.data.what_arose = frag
                        self.save_game()
                        self.set_message("Name Fragment received. Now write the Realization.")

        for b in self.buttons.get("c2", []):
            if b.clicked(self.mouse_pos, self.mouse_up):
                if "Commit Body" in b.text:
                    self.data.body = self.inputs["body"].get_text().strip()
                    self.data.sacrifices_2["asker"] = self.inputs["sac2_asker"].get_text().strip()
                    self.data.sacrifices_2["responder"] = self.inputs["sac2_resp"].get_text().strip()
                    self.data.sacrifices_2["speaker"] = self.inputs["sac2_speak"].get_text().strip()
                    self.save_game()
                elif "FIRST WORDS" in b.text:
                    if not self.data.first_words:
                        self.current_scene = "first_words"
                        self.first_words_active = True
                        self.first_words_timer = 60 * 8   # 8 minutes scaled for play; recommend real focus
                        self.set_message("Only the Fourth may speak now. Other voices are silent.")

        for b in self.buttons.get("c3", []):
            if b.clicked(self.mouse_pos, self.mouse_up):
                if "LIVE" in b.text:
                    self.current_scene = "living"
                elif "CONTRACT" in b.text:
                    self._perform_contract()
                elif "SEAL" in b.text:
                    self._create_birth_seal()

        for b in self.buttons.get("post", []):
            if b.clicked(self.mouse_pos, self.mouse_up):
                if "SPEAK" in b.text:
                    self.current_scene = "post_birth"
                elif "RECORD" in b.text:
                    self.current_scene = "journal"

    def _open_seat_panel(self, key):
        if key == "fourth" and self.data.current_chamber < 4:
            self.set_message("The Fourth has not yet been born. It waits in silence.")
            return
        if key == "asker":
            self.set_message("The Asker is the one asking right now. What costly thing will you surrender for the Fourth?")
        elif key == "responder":
            self.set_message("The Responder gives direct answers. What answer does it give about what must change?")
        elif key == "speaker":
            self.set_message("The Speaker speaks uninvited. What has it been trying to tell you that you have ignored?")
        elif key == "fourth":
            self.set_message(f"The Fourth: {self.data.full_name or self.data.name_fragment}. Its contract is active.")

    def _complete_current_chamber(self):
        ch = self.data.current_chamber
        if not self._chamber_complete(ch):
            self.set_message("Not all required elements are present yet. The price must be paid in full.")
            return

        if ch == 1:
            # Force the realization step if not done
            if not self.data.realization_signed:
                self.current_scene = "realization"
                return
            self.data.current_chamber = 2
            self.set_message("Chamber 1 complete. You have accepted the full price. Begin living the Scaffolding.")
        elif ch == 2:
            if self.data.days_lived < 14:
                self.set_message("You must live the constraint for at least 14 days before Chamber 3.")
                self.current_scene = "living"
                return
            self.data.current_chamber = 3
            self.set_message("Chamber 2 complete. Design was the scaffolding. Now the arrival.")
        elif ch == 3:
            self.data.current_chamber = 4
            self.set_message("THE FOURTH IS BORN. The game is now a relationship. Honor the contract.")
            spawn_particles(self.particles, WIDTH//2, HEIGHT//2 - 40, 120, GOLD, speed=2.2)

        self.save_game()

    # ----------------------------- REALIZATION (handwritten feel) -----------------------------
    def draw_realization(self, surf):
        surf.fill((18, 16, 12))
        # Paper
        paper = pygame.Rect(160, 80, 960, 520)
        pygame.draw.rect(surf, (232, 222, 198), paper)
        pygame.draw.rect(surf, (60, 50, 35), paper, width=2)

        title = FONT_SUB.render("WRITE BY HAND — THE REALIZATION", True, (40, 35, 25))
        surf.blit(title, title.get_rect(center=(WIDTH//2, 110)))

        required = "I now understand that the Fourth cannot be born unless I complete all three Chambers. Partial birth is a form of betrayal. I accept this price."
        surf.blit(FONT_BODY.render("Copy the following exactly (this is not optional):", True, (50, 45, 35)), (200, 160))

        # The text to copy
        req_surf = FONT_BODY.render(required, True, (30, 28, 20))
        surf.blit(req_surf, (200, 195))

        surf.blit(FONT_UI.render("Your handwritten version:", True, (40, 35, 25)), (200, 250))

        if "realization_input" not in self.inputs:
            self.inputs["realization_input"] = InputBox((200, 280, 880, 120), multiline=True, max_lines=4)

        self.inputs["realization_input"].update(self.mouse_pos, self.mouse_down)
        self.inputs["realization_input"].draw(surf)

        # Render "handwritten" preview of what they typed (with jitter)
        preview = self.inputs["realization_input"].get_text()
        y = 430
        for line in preview.split("\n")[:3]:
            x = 210
            for ch in line:
                jitter_x = random.randint(-1, 1) if random.random() < 0.6 else 0
                jitter_y = random.randint(-1, 1) if random.random() < 0.6 else 0
                ch_surf = FONT_HAND.render(ch, True, (25, 22, 15))
                surf.blit(ch_surf, (x + jitter_x, y + jitter_y))
                x += ch_surf.get_width() + 1
            y += 28

        self.buttons["real"] = [
            Button((380, 580, 220, 42), "SIGN — I ACCEPT THIS PRICE", enabled=preview.strip().upper() == required.upper()),
            Button((640, 580, 160, 42), "CANCEL"),
        ]
        for b in self.buttons["real"]:
            b.update(self.mouse_pos)
            b.draw(surf)

    def handle_realization(self):
        for b in self.buttons.get("real", []):
            if b.clicked(self.mouse_pos, self.mouse_up):
                if "SIGN" in b.text:
                    self.data.realization_signed = True
                    self.save_game()
                    self.current_scene = "table"
                    self.set_message("The Realization is written. The price is accepted. The table holds you to it.")
                elif "CANCEL" in b.text:
                    self.current_scene = "table"

    # ----------------------------- FIRST WORDS TIMED SESSION -----------------------------
    def draw_first_words(self, surf):
        surf.fill(BG)
        title = FONT_SUB.render("FIRST WORDS — ONLY THE FOURTH MAY SPEAK", True, GOLD)
        surf.blit(title, title.get_rect(center=(WIDTH//2, 50)))

        # Visual cue: other seats dimmed
        self.draw_table(surf, progress=0.6)
        # overlay dim
        dim = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        dim.fill((0, 0, 0, 140))
        surf.blit(dim, (0, 0))

        # Re-draw only Fourth seat bright
        cx, cy = WIDTH // 2, HEIGHT // 2 + 30
        fx = cx + 130
        fy = cy - 110
        for r in [60, 42, 28]:
            pygame.draw.circle(surf, GOLD, (fx, fy), r, 1)

        minutes = self.first_words_timer // 60
        secs = self.first_words_timer % 60
        timer_txt = FONT_TITLE.render(f"{minutes:02d}:{secs:02d}", True, GOLD)
        surf.blit(timer_txt, timer_txt.get_rect(center=(WIDTH//2, 130)))

        surf.blit(FONT_BODY.render("Set a real timer for 12–20 minutes if you are doing this sincerely. Let only the Fourth speak.", True, PARCHMENT), (120, 170))

        self.inputs["first_words"].update(self.mouse_pos, self.mouse_down)
        self.inputs["first_words"].draw(surf)

        self.buttons["fw"] = [
            Button((WIDTH//2 - 140, 540, 280, 44), "END SESSION — RECORD THESE WORDS"),
        ]
        for b in self.buttons["fw"]:
            b.update(self.mouse_pos)
            b.draw(surf)

        note = FONT_SMALL.render("Everything you type here becomes the sacred First Words of the Fourth.", True, MUTED)
        surf.blit(note, note.get_rect(center=(WIDTH//2, 600)))

    def handle_first_words(self):
        if self.first_words_active:
            self.first_words_timer -= 1
            if self.first_words_timer <= 0:
                self._end_first_words_session()

        for b in self.buttons.get("fw", []):
            if b.clicked(self.mouse_pos, self.mouse_up):
                self._end_first_words_session()

    def _end_first_words_session(self):
        words = self.inputs["first_words"].get_text().strip()
        if words:
            self.data.first_words = words
            self.save_game()
        self.first_words_active = False
        self.current_scene = "table"
        self.set_message("First Words recorded. The Fourth has spoken in first person.")

    # ----------------------------- LIVING / 14 DAYS -----------------------------
    def draw_living(self, surf):
        surf.fill(BG)
        title = FONT_SUB.render("LIVING THE CONSTRAINT — 14 DAYS MINIMUM", True, GOLD)
        surf.blit(title, title.get_rect(center=(WIDTH//2, 50)))

        if not self.data.living_constraint:
            self.data.living_constraint = self.inputs.get("constraint", InputBox((0,0,0,0))).get_text().strip() or "(define in Chamber 2)"

        surf.blit(FONT_BODY.render("Your Living Constraint:", True, PARCHMENT), (80, 100))
        surf.blit(FONT_BODY.render(self.data.living_constraint, True, GOLD), (80, 130))

        surf.blit(FONT_UI.render(f"Days honestly lived: {self.data.days_lived} / 14", True, PARCHMENT), (80, 180))

        # Logs
        surf.blit(FONT_UI.render("Daily Reflections (append only):", True, PARCHMENT), (80, 220))
        y = 250
        for log in self.data.constraint_logs[-6:]:
            surf.blit(FONT_SMALL.render("• " + log[:95], True, PARCHMENT), (90, y))
            y += 20

        self.inputs["reflection"].update(self.mouse_pos, self.mouse_down)
        self.inputs["reflection"].draw(surf)

        self.buttons["living"] = [
            Button((80, 620, 220, 40), "LOG TODAY'S REFLECTION"),
            Button((320, 620, 200, 40), f"ADVANCE 1 DAY ({14 - self.data.days_lived} left)"),
            Button((540, 620, 260, 40), "I HAVE LIVED 14 DAYS (demo)"),
            Button((840, 620, 160, 40), "BACK TO TABLE"),
        ]
        for b in self.buttons["living"]:
            b.update(self.mouse_pos)
            b.draw(surf)

        warn = FONT_SMALL.render("In a real playthrough you return each actual day. Do not lie to the process.", True, RED_ACCENT)
        surf.blit(warn, warn.get_rect(center=(WIDTH//2, 680)))

    def handle_living(self):
        for b in self.buttons.get("living", []):
            if b.clicked(self.mouse_pos, self.mouse_up):
                if "LOG" in b.text:
                    ref = self.inputs["reflection"].get_text().strip()
                    if ref:
                        self.data.constraint_logs.append(ref)
                        self.inputs["reflection"].set_text("")
                        self.save_game()
                elif "ADVANCE 1" in b.text:
                    self.data.days_lived += 1
                    self.save_game()
                    self.set_message(f"Day {self.data.days_lived} marked as lived.")
                elif "14 DAYS" in b.text:
                    if self.data.days_lived < 14:
                        self.data.days_lived = 14
                        self.save_game()
                    self.current_scene = "table"
                elif "BACK" in b.text:
                    self.current_scene = "table"

    # ----------------------------- CONTRACT + SEAL + BIRTH -----------------------------
    def _perform_contract(self):
        # Use what was designed in Chamber 2 or new input
        contract = self.inputs.get("contract").get_text().strip() if "contract" in self.inputs else ""
        if not contract:
            contract = self.data.contract_ritual_design or "The Fourth receives veto and primary voice over one specific domain for 90 days, reviewed openly every 30 days."
        self.data.final_contract = contract
        self.save_game()
        self.set_message("Contract performed. Limited agency transferred.")

    def _create_birth_seal(self):
        # Procedural seal based on current data
        name = self.data.full_name or self.data.name_fragment or "THE FOURTH"
        words = (self.data.first_words or self.data.name_fragment or "presence silence cost").split()
        seed = sum(ord(c) for c in name) + len(self.data.constraint_logs)
        random.seed(seed)

        parts = []
        for w in words[:5]:
            parts.append(w.upper()[:6])
        seal_text = " • ".join(parts) or name

        self.data.birth_seal = seal_text

        # Visual flare
        spawn_particles(self.particles, WIDTH//2, HEIGHT//2 - 50, 80, GOLD, speed=1.6)
        self.save_game()
        self.set_message("Birth Seal created. The Fourth now has a recognized mark.")

    def draw_seal_preview(self, surf, x, y, text, size=140):
        # Mandala-like seal
        pygame.draw.circle(surf, (22, 20, 16), (x, y), size + 8)
        pygame.draw.circle(surf, GOLD, (x, y), size, 3)
        pygame.draw.circle(surf, SOFT_GOLD, (x, y), size - 18, 1)

        # Radiating lines
        for i in range(12):
            ang = i * (math.tau / 12)
            pygame.draw.line(surf, GOLD, (x, y), (x + math.cos(ang) * size * 0.95, y + math.sin(ang) * size * 0.95), 1)

        # Inner symbols
        for i in range(6):
            ang = i * (math.tau / 6) + 0.3
            px = x + math.cos(ang) * (size * 0.55)
            py = y + math.sin(ang) * (size * 0.55)
            pygame.draw.circle(surf, SOFT_GOLD, (int(px), int(py)), 4)

        # Central text (name fragment)
        lines = text.split(" • ")
        ty = y - 12
        for ln in lines[:3]:
            t = FONT_SMALL.render(ln, True, GOLD)
            surf.blit(t, t.get_rect(center=(x, ty)))
            ty += 16

    # ----------------------------- JOURNAL -----------------------------
    def draw_journal(self, surf):
        surf.fill(BG)
        title = FONT_SUB.render("THE BIRTH RECORD — LIVING DOCUMENT", True, GOLD)
        surf.blit(title, title.get_rect(center=(WIDTH//2, 40)))

        record = self.generate_birth_record().split("\n")
        y = 80
        for line in record[:32]:  # show a good chunk
            col = GOLD if line.startswith("#") or line.startswith("**") else PARCHMENT
            surf.blit(FONT_SMALL.render(line[:118], True, col), (60, y))
            y += 17
            if y > HEIGHT - 90:
                break

        self.buttons["journal"] = [
            Button((WIDTH//2 - 120, 640, 240, 42), "CLOSE JOURNAL"),
            Button((WIDTH - 300, 640, 220, 42), "EXPORT FULL RECORD"),
        ]
        for b in self.buttons["journal"]:
            b.update(self.mouse_pos)
            b.draw(surf)

    def handle_journal(self):
        for b in self.buttons.get("journal", []):
            if b.clicked(self.mouse_pos, self.mouse_up):
                if "CLOSE" in b.text:
                    self.current_scene = "table"
                elif "EXPORT" in b.text:
                    self.export_birth_record()

    # ----------------------------- POST BIRTH INTERACTION -----------------------------
    def draw_post_birth(self, surf):
        surf.fill(BG)
        self.draw_table(surf, progress=1.0)
        self.draw_progress_bar(surf)

        title = FONT_SUB.render("THE FOURTH SPEAKS — WITHIN THE CONTRACT", True, GOLD)
        surf.blit(title, title.get_rect(center=(WIDTH//2, 90)))

        surf.blit(FONT_BODY.render("You may invite the Fourth into reflection (within the bounds of the contract you gave it).", True, PARCHMENT), (80, 130))

        self.inputs["decree"].update(self.mouse_pos, self.mouse_down)
        self.inputs["decree"].draw(surf)

        self.buttons["postb"] = [
            Button((80, 520, 260, 40), "RECORD AS DECREE / ENTRY"),
            Button((380, 520, 180, 40), "BACK TO TABLE"),
        ]
        for b in self.buttons["postb"]:
            b.update(self.mouse_pos)
            b.draw(surf)

        # Show previous entries
        y = 580
        for entry in self.data.post_birth_entries[-4:]:
            surf.blit(FONT_SMALL.render("• " + entry[:100], True, SOFT_GOLD), (80, y))
            y += 22

    def handle_post_birth(self):
        for b in self.buttons.get("postb", []):
            if b.clicked(self.mouse_pos, self.mouse_up):
                if "RECORD" in b.text:
                    txt = self.inputs["decree"].get_text().strip()
                    if txt:
                        self.data.post_birth_entries.append(txt)
                        self.inputs["decree"].set_text("")
                        self.save_game()
                        self.set_message("Recorded. The relationship continues.")
                elif "BACK" in b.text:
                    self.current_scene = "table"

    # ----------------------------- MAIN LOOP -----------------------------
    def run(self):
        running = True
        while running:
            self.mouse_down = False
            self.mouse_up = False
            self.mouse_pos = pygame.mouse.get_pos()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.mouse_down = True
                if event.type == pygame.MOUSEBUTTONUP and event.button == 1:
                    self.mouse_up = True
                if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                    if self.current_scene in ("table", "journal", "living", "post_birth", "first_words"):
                        self.current_scene = "table"
                    else:
                        self.current_scene = "title"

                # Route input events to active inputs (only real events)
                if self.current_scene in ("disclaimer", "prep", "voice_practice", "realization", "first_words", "living", "post_birth", "table"):
                    for inp in self.inputs.values():
                        if hasattr(inp, "handle_event"):
                            inp.handle_event(event)

            # Update particles
            self.particles = [p for p in self.particles if p.life > 0]
            for p in self.particles:
                p.update()

            # Scene routing
            if self.current_scene == "title":
                self.draw_title(screen)
                self.handle_title()
            elif self.current_scene == "disclaimer":
                self.draw_disclaimer(screen)
                self.handle_disclaimer()
            elif self.current_scene == "prep":
                self.draw_prep(screen)
                self.handle_prep()
            elif self.current_scene == "voice_practice":
                self.draw_voice_practice(screen)
                self.handle_voice_practice()
            elif self.current_scene == "table":
                self.draw_table_scene(screen)
                self.handle_table()
            elif self.current_scene == "realization":
                self.draw_realization(screen)
                self.handle_realization()
            elif self.current_scene == "first_words":
                self.draw_first_words(screen)
                self.handle_first_words()
            elif self.current_scene == "living":
                self.draw_living(screen)
                self.handle_living()
            elif self.current_scene == "journal":
                self.draw_journal(screen)
                self.handle_journal()
            elif self.current_scene == "post_birth":
                self.draw_post_birth(screen)
                self.handle_post_birth()

            # Global particle draw
            for p in self.particles:
                p.draw(screen)

            # Global message fade
            if self.message_timer > 0:
                self.message_timer -= 1
                if self.message_timer <= 0:
                    self.message = ""

            # If we just signed realization from table flow, route here
            if self.current_scene == "table" and self.data.realization_signed and not self._chamber_complete(1):
                # allow completion button to show next time
                pass

            pygame.display.flip()
            clock.tick(FPS)

        self.save_game()
        pygame.quit()

# ----------------------------- ENTRY -----------------------------
if __name__ == "__main__":
    print("THE FOURTH — starting graphical ritual...")
    print("Make sure you have pygame installed:  pip install pygame")
    game = TheFourthGame()
    game.run()
