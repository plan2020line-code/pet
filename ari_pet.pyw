# -*- coding: utf-8 -*-
"""
데스크톱 펫 '스누피' — 스누피 조쿨 + Gemini AI 비서
- 다른 창 위에 항상 떠서 화면 아래(작업표시줄 바로 위)를 따라 걸어다님
- 마우스가 가까이 오면 마우스를 쳐다봄
- 클릭하면 폴짝 뛰면서 응원 한마디
- 우클릭 메뉴:
  - AI 비서: 스누피에게 물어보기 / 매일·매주 알림 규칙 관리 / Gemini API 키 설정 / Google 계정 연동
  - 기본 기능: 응원해 줘 / 웃긴 말 해 줘 / 안부 물어봐 / 이름 바꾸기 / 이미지 바꾸기 / 숨기기 / 종료
- 작업표시줄 트레이 아이콘: 숨기기·보이기 / 이름 바꾸기 / 자동 실행 켜고 끄기 / 종료
- PC를 켤 때 자동 실행 (기본 켜짐)

[내 이미지로 바꾸기]
가장 쉬운 방법: 우클릭(또는 트레이) 메뉴 → 이미지 바꾸기 → 동작별로 그림 고르기. 바로 바뀌고 저장돼요.
폴더로 넣는 방법: 이 파일(또는 exe)과 같은 위치에 pet_images 폴더를 만들고 아래 이름으로 PNG를 넣으세요.
  walk1.png, walk2.png  걷는 동작 (번갈아 표시)
  sit.png               멈춰서 쉬기
  look.png              마우스 쳐다보기
  cheer.png             클릭했을 때
하나만 있어도 동작하며, 없는 동작은 있는 이미지로 대신합니다.
배경이 투명한 PNG를 쓰세요. 이미지 처리에는 Pillow가 필요합니다: pip install pillow

[이름 바꾸기]
방법 1) pet_images 폴더에 name.txt 를 만들고 첫 줄에 이름을 적기
방법 2) 우클릭 또는 트레이 메뉴의 '이름 바꾸기' (이게 우선 적용됨, 비우면 원래대로)
"""
import tkinter as tk
from tkinter import simpledialog, filedialog
import random
import math
import os
import sys
import json
import time
import queue
import threading
import datetime
import re
import shutil
import urllib.request
import webbrowser
import subprocess

GENAI_ERR = ""
try:
    from google import genai
    from google.genai import types
    HAS_GENAI = True
except Exception as e:
    genai = None
    types = None
    HAS_GENAI = False
    GENAI_ERR = str(e)

GOOGLE_AUTH_ERR = ""
try:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    HAS_GOOGLE_AUTH = True
except Exception as e:
    Request = None
    Credentials = None
    InstalledAppFlow = None
    build = None
    HAS_GOOGLE_AUTH = False
    GOOGLE_AUTH_ERR = str(e)

try:  # 고해상도 모니터에서 흐릿해지지 않도록
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

# ===== 설정 =====
DEFAULT_NAME = "스누피"
IMAGE_DIR = "pet_images"      # 이미지 폴더 이름
PET_HEIGHT = 130              # 이미지 캐릭터 키 (픽셀, 100% 배율 기준)
IMAGES_FACE_RIGHT = True      # 넣은 이미지가 오른쪽을 보고 있으면 True
WALK_SPEED = 1.5              # 걷는 속도
APP_ID = "AriPet"
OLD_APP_IDS = ("KongiPet",)   # 예전 버전 자동 실행 등록은 정리

GEMINI_MODEL = "gemini-4-hydrogen"
GOOGLE_SCOPES = [
    "https://www.googleapis.com/auth/gmail.readonly",
    "https://www.googleapis.com/auth/calendar",
]
WEEKDAYS_KR = ["월", "화", "수", "목", "금", "토", "일"]

KEY = "#ff00fe"  # 투명 처리용 색 (화면에 안 보이고 클릭도 통과)
ORANGE, ORANGE_D, LINE = "#FF9A3C", "#E8772A", "#7A3A10"
SHINE, LEAF, LEAF_D = "#FFD3A1", "#6CC46F", "#2F7A3A"
BLUSH, MOUTH = "#FF7A7A", "#B23A2A"
HEART, SPARK = "#FF6B8A", "#FFC23C"

# ===== 대사 (스누피 & 피너츠 테마) =====
CHEERS = [
    "위를 바라봐. 계속 위를 바라봐. 그게 바로 인생의 비결이야.",
    "인생이란 좋은 친구와 함께 나아가는 길이야.",
    "행복이란 따뜻한 강아지를 안는 거야.",
    "어제로부터 배우고, 오늘을 살며, 내일을 기대하고, 오후에는 푹 쉬는 거야.",
    "세상이 너를 다른 사람으로 만들려 할 때, 그냥 너 자신으로 남아 있어.",
    "절대 포기하지 마! 내일은 또 새로운 태양이 떠오르니까.",
    "산더미 같은 추억보다 한 줌의 희망이 훨씬 더 중요해.",
    "네가 누구인지, 네가 가진 것에 만족해. 그러면 아무것도 부족하지 않을 거야.",
    "오늘은 좋은 날이 될 거야. 내가 그렇게 결정했거든!",
    "인생의 폭풍우 속에서 춤추는 법을 배우는 거야.",
    "고개를 꼿꼿이 들고, 세상을 똑바로 마주 봐!",
    "진정한 친구는 네가 짖을 때도 네 마음을 다 이해해 주는 존재야.",
    "매일매일이 다 좋지는 않더라도, 매일 그 안에는 분명 좋은 일이 하나씩 있어.",
    "가끔은 실패할 걸 알면서도 기꺼이 도전해야 할 때가 있어.",
    "중요한 건 목적지가 아니라, 지금 함께 걷고 있는 이 순간이야.",
    "웃어봐! 세상 모든 사람에게 너의 기분 좋은 에너지를 보여주는 거야.",
]

JOKES = [
    "진정한 성숙함이란 고양이를 물고 싶은 충동을 참아내는 거야.",
    "비글의 심기를 건드리는 건 절대 금물이야!",
    "친애하는 국세청(IRS)께, 저를 우편물 발송 명단에서 빼주시기 바랍니다.",
    "남들을 이해하려고 애쓰는 대신, 남들이 나를 이해하게 만들겠어.",
    "할 말이 없을 때는 괜히 짖지 않는 법이야.",
    "개집 밖으로 나가는 건 위험해. 세상은 온통 이해할 수 없는 일투성이거든.",
    "나는 인류를 사랑해... 다만 사람들을 견딜 수 없을 뿐이지!",
    "어떤 문제도 너무 크거나 복잡해서 도망치지 못할 정도는 아니야!",
    "인생에 목적이나 방향, 의미가 전혀 없어도 나는 그냥 행복해!",
    "저녁 밥그릇이 다가오는 소리만큼 아름다운 음악은 세상에 없어.",
    "아침에 일어나서 밥 먹고, 낮잠 자고, 또 밥 먹고 자는 게 완벽한 인생이지.",
    "고양이는 개가 얼마나 우월한 동물인지 보여주기 위해 존재해.",
    "만약 모든 사람이 내 의견에 동의한다면, 다들 옳은 길을 가는 걸 텐데 말이야.",
    "고개를 들고 계속 싸우면 언젠가 이길 거야. 정말 그렇게 믿냐고? 솔직히 아니.",
    "젊어 보이는 최고의 비결은 그냥 늦게 태어나는 거야.",
    "하루에 사과 한 알이면 의사를 멀리할 수 있대. 물론 정확히 던져서 맞췄을 때 얘기지만!",
]

CHECKINS = {
    "dawn": [
        "새벽 3시에 하는 생각과 정오에 하는 생각은 완전히 달라. 지금은 푹 자자.",
        "내 걱정거리들이 자기들끼리 또 걱정을 낳고 있어. 잠시 숨 좀 고르자.",
    ],
    "morning": [
        "나는 새로운 철학을 세웠어. 한 번에 하루치씩만 걱정하기로!",
        "오늘 기분이 어때? 꼬리를 흔들 기분인지, 아니면 구석에 웅크리고 싶은 날인지 알려줘.",
        "오늘 세상이 끝날까 봐 걱정하지 마. 호주에서는 이미 내일이 시작됐으니까.",
    ],
    "lunch": [
        "세상 모든 고민은 일단 낮잠 한숨 자고 나서 생각하자.",
        "바쁘게 달리다 가끔은 멈춰 서서 하늘의 구름 모양을 구경해 봐.",
    ],
    "afternoon": [
        "남들보다 조금 느려도 괜찮아. 중요한 건 멈추지 않고 걷는 거야.",
        "비가 내리는 날엔 창밖을 보며 조용히 쉬는 게 최고야.",
        "거창한 게 아니어도 돼. 오늘 산책길에 맡은 풀냄새 하나로도 충분해.",
    ],
    "evening": [
        "오늘 하루도 정말 고생 많았어. 이제 모든 걱정은 내려놓고 편안한 밤 보내.",
        "현관문 소리가 들릴 때가 하루 중 가장 행복한 순간이야. 얼른 와!",
    ],
    "any": [
        "텅 빈 우편함만큼 공허하게 메아리치는 건 세상에 없어. 오늘 안부 전할 곳은 없니?",
        "내 옆에 와서 앉아. 아무 말 안 해도 그냥 함께 있으면 괜찮을 거야.",
        "문득 찬 바람이 불어올 땐, 곁에 있는 따뜻한 존재를 꼭 안아줘.",
        "먹구름이 낀 날도 있지만, 구름 위에는 언제나 맑은 하늘이 있어.",
    ],
}


def checkin_line():
    h = time.localtime().tm_hour
    slot = ("dawn" if h < 5 or h >= 23 else "morning" if h < 11 else
            "lunch" if h < 14 else "afternoon" if h < 18 else "evening")
    pool = CHECKINS[slot] * 2 + CHECKINS["any"]
    return random.choice(pool)


def has_batchim(word):
    ch = word[-1:] if word else ""
    if "가" <= ch <= "힣":
        return (ord(ch) - 0xAC00) % 28 != 0
    return False


def call_name(name):        # 스누피야 / 스눞아
    return name + ("아" if has_batchim(name) else "야")


def iyeyo(name):            # 스누피예요 / 스눞이에요
    return name + ("이에요" if has_batchim(name) else "예요")


# ===== 경로 / 설정 저장 / 자동 실행 / 중복 실행 방지 =====
def app_dir():
    if getattr(sys, "frozen", False):   # exe로 만든 경우: exe가 있는 폴더 기준
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


CONF_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), APP_ID)
CONF_FILE = os.path.join(CONF_DIR, "settings.json")
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"


def load_conf():
    try:
        with open(CONF_FILE, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_conf(conf):
    try:
        os.makedirs(CONF_DIR, exist_ok=True)
        with open(CONF_FILE, "w", encoding="utf-8") as f:
            json.dump(conf, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def launch_command():
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}"'
    exe = sys.executable
    pyw = os.path.join(os.path.dirname(exe), "pythonw.exe")
    if os.path.exists(pyw):
        exe = pyw
    return f'"{exe}" "{os.path.abspath(__file__)}"'


def set_autostart(on):
    """PC를 켤 때 자동 실행 (현재 사용자 레지스트리 Run 키)"""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY, 0, winreg.KEY_SET_VALUE) as k:
            for old in OLD_APP_IDS:
                try:
                    winreg.DeleteValue(k, old)
                except FileNotFoundError:
                    pass
            if on:
                winreg.SetValueEx(k, APP_ID, 0, winreg.REG_SZ, launch_command())
            else:
                try:
                    winreg.DeleteValue(k, APP_ID)
                except FileNotFoundError:
                    pass
        return True
    except Exception:
        return False


def already_running():
    try:
        import ctypes
        ctypes.windll.kernel32.CreateMutexW(None, False, "Local\\" + APP_ID + "_mutex")
        return ctypes.windll.kernel32.GetLastError() == 183  # ERROR_ALREADY_EXISTS
    except Exception:
        return False


def work_area(root):
    """작업표시줄을 뺀 화면 영역"""
    try:
        import ctypes
        from ctypes import wintypes
        r = wintypes.RECT()
        ctypes.windll.user32.SystemParametersInfoW(0x30, 0, ctypes.byref(r), 0)
        if r.right > r.left:
            return r.left, r.top, r.right, r.bottom
    except Exception:
        pass
    return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight() - 48


def make_tray_image():
    """트레이 아이콘: 사용자가 넣은 스누피 이미지 우선 사용, 없으면 스누피 스타일 기본 아이콘"""
    from PIL import Image, ImageDraw, ImageOps
    for folder in image_folders():
        for name in ("tray", "look", "cheer", "walk1", "sit", "walk2"):
            for ext in (".png", ".webp", ".gif", ".jpg", ".jpeg"):
                p = os.path.join(folder, name + ext)
                if os.path.exists(p):
                    try:
                        im = Image.open(p).convert("RGBA")
                        im = ImageOps.contain(im, (60, 60), Image.LANCZOS)
                        canvas = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
                        canvas.paste(im, ((64 - im.width) // 2, (64 - im.height) // 2), im)
                        return canvas
                    except Exception:
                        pass
    # 이미지가 없을 때 내장된 스누피 조쿨 아이콘 사용
    import base64, io
    _TRAY_PNG_B64 = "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"
    return Image.open(io.BytesIO(base64.b64decode(_TRAY_PNG_B64))).convert("RGBA")


def read_name_file():
    try:
        with open(os.path.join(app_dir(), IMAGE_DIR, "name.txt"), encoding="utf-8-sig") as f:
            n = f.readline().strip()
            return n[:12] or None
    except Exception:
        return None


SLOTS = (("walk1", "걷기 1"), ("walk2", "걷기 2"), ("sit", "쉬기"),
         ("look", "쳐다보기"), ("cheer", "신남(클릭)"))
USER_IMG_DIR = os.path.join(CONF_DIR, IMAGE_DIR)   # 메뉴로 고른 그림이 저장되는 곳


def image_folders():
    return [USER_IMG_DIR, os.path.join(app_dir(), IMAGE_DIR)]


def load_images(S, faces_right=True):
    """메뉴로 고른 그림 → exe 옆 pet_images 폴더 순서로 찾아서 좌/우 방향 이미지로 준비"""
    found = {}
    for name, _ in SLOTS:
        for folder in image_folders():
            for ext in (".png", ".webp", ".gif", ".jpg", ".jpeg"):
                p = os.path.join(folder, name + ext)
                if os.path.exists(p):
                    found[name] = p
                    break
            if name in found:
                break
    if not found:
        return None, None
    try:
        from PIL import Image, ImageTk, ImageOps
    except ImportError:
        return None, "이미지를 쓰려면 Pillow가 필요해요.\n명령 프롬프트에서: pip install pillow"
    h = int(PET_HEIGHT * S)
    imgs = {}
    try:
        for name, p in found.items():
            im = Image.open(p).convert("RGBA")
            w = max(1, round(im.width * h / im.height))
            im = im.resize((w, h), Image.LANCZOS)
            # 반투명 가장자리는 투명/불투명 둘 중 하나로 정리 (분홍 테두리 방지)
            mask = im.getchannel("A").point(lambda a: 255 if a >= 128 else 0)
            flat = Image.new("RGB", im.size, KEY)
            flat.paste(im.convert("RGB"), mask=mask)
            right = flat if faces_right else ImageOps.mirror(flat)
            imgs[name] = {1: ImageTk.PhotoImage(right),
                          -1: ImageTk.PhotoImage(ImageOps.mirror(right)), "w": w, "h": h}
    except Exception as e:
        return None, f"이미지를 읽지 못했어요: {e}"
    first = next(iter(imgs.values()))
    imgs.setdefault("walk1", imgs.get("walk2", first))
    imgs.setdefault("walk2", imgs["walk1"])
    imgs.setdefault("look", imgs["walk1"])
    imgs.setdefault("sit", imgs["walk1"])
    imgs.setdefault("cheer", imgs["look"])
    return imgs, None


class Pet:
    def __init__(self):
        root = self.root = tk.Tk()
        self.S = S = max(1.0, root.winfo_fpixels("1i") / 96.0)
        self.conf = load_conf()
        warn = self.load_pet_images()
        self.name = self.conf.get("name") or read_name_file() or DEFAULT_NAME
        root.title(self.name)

        root.overrideredirect(True)          # 테두리·제목표시줄 없음
        root.attributes("-topmost", True)    # 항상 위
        try:
            root.attributes("-transparentcolor", KEY)
        except tk.TclError:
            pass
        root.configure(bg=KEY)
        self.cv = tk.Canvas(root, width=self.W, height=self.H, bg=KEY,
                            highlightthickness=0, bd=0)
        self.cv.pack()

        self.L, self.T, self.R, self.B = work_area(root)
        self.x = random.uniform(self.L, max(self.L, self.R - self.W))
        self.y = self.B - self.H
        self.facing = random.choice((1, -1))
        self.state, self.timer = "walk", random.randint(150, 400)
        self.t, self.phase, self.wag = 0, 0.0, 0.0
        self.jump, self.vy, self.squash = 0.0, 0.0, 0.0
        self.msg, self.msg_t = None, 0
        self.last = {}
        self.parts = []
        self.blink = 0

        self.ai_client = None
        self.ai_chat = None
        self._api_win = None
        self._google_win = None
        self._rules_win = None
        self._pkg_win = None
        self._init_gemini()

        self.cv.bind("<Button-1>", lambda e: self.say("cheer"))
        self.cv.bind("<Button-3>", self.popup)
        self.menu = tk.Menu(root, tearoff=0)
        self.build_menu()

        # 자동 실행: 기본값 켜짐. 실행할 때마다 현재 위치로 다시 등록
        self.autostart = self.conf.get("autostart", True)
        set_autostart(self.autostart)

        self.hidden = False
        self.alive = True
        self.q = queue.Queue()
        self.tray = None
        self.start_tray()
        self.start_assistant_loop()
        root.protocol("WM_DELETE_WINDOW", self.quit)

        if warn:
            self.msg, self.msg_t = warn, 300
        root.geometry(f"{self.W}x{self.H}+{int(self.x)}+{int(self.y)}")
        root.after(30, self.loop)
        root.after(800, self.check_first_ai_setup)

    # ---------- AI 비서 (Gemini + Google OAuth + 규칙) ----------
    def _current_email(self):
        return self.conf.get("current_google_email", "")

    def _get_active_api_key(self):
        email = self._current_email()
        account_keys = self.conf.get("account_keys", {})
        if email and account_keys.get(email):
            return account_keys[email]
        return self.conf.get("gemini_api_key") or os.environ.get("GEMINI_API_KEY") or ""

    def _save_active_api_key(self, key):
        email = self._current_email()
        if email:
            self.conf.setdefault("account_keys", {})[email] = key
        else:
            self.conf["gemini_api_key"] = key
        self.conf["ai_setup_skipped"] = False
        save_conf(self.conf)

    def _token_path_for(self, email=""):
        if email:
            safe = re.sub(r"[^a-zA-Z0-9_.-]", "_", email)
            return os.path.join(CONF_DIR, f"google_token_{safe}.json")
        return os.path.join(CONF_DIR, "google_token.json")

    def _init_gemini(self):
        if not HAS_GENAI:
            self.ai_client = None
            self.ai_chat = None
            return
        api_key = self._get_active_api_key()
        if not api_key:
            self.ai_client = None
            self.ai_chat = None
            return
        try:
            self.ai_client = genai.Client(api_key=api_key)
            self.ai_chat = self.ai_client.chats.create(
                model=GEMINI_MODEL,
                config=types.GenerateContentConfig(
                    system_instruction=(
                        f"너는 사용자의 데스크톱 펫 비서 '{self.name}'야. "
                        "한국어로 2~3문장 이내로 다정하고 간결하게 답해 줘. "
                        "사용자가 일정 등록을 요청하면 add_calendar_event 도구를 사용해."
                    ),
                    tools=[self.add_calendar_event],
                ),
            )
        except Exception:
            self.ai_client = None
            self.ai_chat = None

    def check_first_ai_setup(self):
        if not HAS_GENAI:
            if not self.conf.get("ai_setup_skipped", False):
                self.open_package_install_dialog(GENAI_ERR)
            return
        has_key = bool(self._get_active_api_key())
        skipped = self.conf.get("ai_setup_skipped", False)
        if not has_key and not skipped:
            self.open_api_setup_dialog()

    def open_package_install_dialog(self, err_detail=""):
        if self._pkg_win and self._pkg_win.winfo_exists():
            self._pkg_win.lift()
            self._pkg_win.focus_force()
            return

        win = tk.Toplevel(self.root)
        self._pkg_win = win
        win.title(f"{self.name} - AI 패키지 설치 안내")
        win.resizable(False, False)
        win.attributes("-topmost", True)

        frame = tk.Frame(win, padx=18, pady=16)
        frame.pack(fill="both", expand=True)

        tk.Label(
            frame,
            text="AI 비서 기능을 쓰려면 패키지가 필요해요!",
            font=("맑은 고딕", 11, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(0, 8))

        is_exe = getattr(sys, "frozen", False)
        if is_exe:
            desc = (
                "현재 실행 파일(.exe) 안에 AI 패키지가 포함되지 않았어요.\n"
                "GitHub의 build.yml을 최신 버전으로 바꾼 뒤 다시 빌드해 주세요."
            )
        else:
            desc = (
                "아래 '자동으로 설치하기' 버튼을 누르거나,\n"
                "명령 프롬프트(cmd)에 아래 명령어를 붙여넣어 설치하세요."
            )
        tk.Label(frame, text=desc, font=("맑은 고딕", 9), justify="left", anchor="w").pack(fill="x", pady=(0, 8))

        if err_detail:
            tk.Label(
                frame, text=f"상세 원인: {err_detail}", font=("맑은 고딕", 8),
                fg="#5f6368", anchor="w", wraplength=380, justify="left"
            ).pack(fill="x", pady=(0, 8))

        cmd = "python -m pip install -U google-genai google-api-python-client google-auth-httplib2 google-auth-oauthlib"
        cmd_row = tk.Frame(frame)
        cmd_row.pack(fill="x", pady=(0, 8))

        cmd_entry = tk.Entry(cmd_row, width=48, font=("Consolas", 8))
        cmd_entry.insert(0, cmd)
        cmd_entry.config(state="readonly")
        cmd_entry.pack(side="left", fill="x", expand=True)

        status_lbl = tk.Label(frame, text="", font=("맑은 고딕", 8), fg="#188038", anchor="w")
        status_lbl.pack(fill="x", pady=(0, 8))

        def copy_cmd():
            win.clipboard_clear()
            win.clipboard_append(cmd)
            status_lbl.config(text="✅ 명령어를 클립보드에 복사했어요!", fg="#188038")

        tk.Button(cmd_row, text="복사", command=copy_cmd, padx=8).pack(side="left", padx=(6, 0))

        btn_row = tk.Frame(frame)
        btn_row.pack(fill="x")

        def on_skip():
            self.conf["ai_setup_skipped"] = True
            save_conf(self.conf)
            win.destroy()

        tk.Button(btn_row, text="나중에 하기", command=on_skip, padx=10).pack(side="left")

        if not is_exe:
            install_btn = tk.Button(
                btn_row, text="자동으로 지금 설치하기", bg="#1a73e8", fg="white", padx=12
            )

            def auto_install():
                install_btn.config(state="disabled", text="설치 중... (1분 정도 걸려요)")
                status_lbl.config(text="패키지를 다운로드하고 설치 중입니다...", fg="#5f6368")

                def worker():
                    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                    pkgs = [
                        "google-genai",
                        "google-api-python-client",
                        "google-auth-httplib2",
                        "google-auth-oauthlib",
                    ]
                    try:
                        proc = subprocess.run(
                            [sys.executable, "-m", "pip", "install", "-U", *pkgs],
                            capture_output=True, text=True, creationflags=flags
                        )
                        ok = proc.returncode == 0
                        err = proc.stderr.strip()[-120:] if not ok else ""
                    except Exception as e:
                        ok, err = False, str(e)

                    def done():
                        if not win.winfo_exists():
                            return
                        if ok:
                            status_lbl.config(
                                text=f"✅ 설치 완료! {self.name} 프로그램을 껐다 다시 실행하면 바로 쓸 수 있어요.",
                                fg="#188038",
                            )
                            install_btn.config(
                                state="normal", text="설치 완료 (창 닫기)", command=win.destroy
                            )
                        else:
                            status_lbl.config(text=f"설치 실패: {err}", fg="#d93025")
                            install_btn.config(state="normal", text="다시 시도")

                    self.root.after(0, done)

                threading.Thread(target=worker, daemon=True).start()

            install_btn.config(command=auto_install)
            install_btn.pack(side="right")
        else:
            tk.Button(btn_row, text="확인", command=win.destroy, padx=12).pack(side="right")

        win.update_idletasks()
        w, h = win.winfo_width(), win.winfo_height()
        x = (win.winfo_screenwidth() - w) // 2
        y = (win.winfo_screenheight() - h) // 2
        win.geometry(f"+{x}+{y}")

    def open_api_setup_dialog(self):
        if not HAS_GENAI:
            self.open_package_install_dialog(GENAI_ERR)
            return
        if self._api_win and self._api_win.winfo_exists():
            self._api_win.lift()
            self._api_win.focus_force()
            return

        win = tk.Toplevel(self.root)
        self._api_win = win
        win.title(f"{self.name} AI 비서 설정 (1단계)")
        win.resizable(False, False)
        win.attributes("-topmost", True)

        frame = tk.Frame(win, padx=18, pady=16)
        frame.pack(fill="both", expand=True)

        tk.Label(
            frame,
            text=f"안녕! {self.name}에게 Gemini AI 두뇌를 연결할 수 있어요.",
            font=("맑은 고딕", 11, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(0, 4))

        cur_email = self._current_email()
        acct_txt = f"현재 Google 계정: {cur_email}" if cur_email else "현재 계정: 기본(공용) — Google 로그인 시 계정별 키가 분리 저장됩니다."
        tk.Label(
            frame, text=acct_txt, font=("맑은 고딕", 8), fg="#1a73e8" if cur_email else "#5f6368", anchor="w"
        ).pack(fill="x", pady=(0, 8))

        guide = (
            "처음이라면 아래 순서대로 천천히 따라 해 보세요:\n\n"
            "1. 아래 파란 링크를 눌러 Google 계정으로 로그인하세요.\n"
            "2. 화면에서 'API 키 만들기' 버튼을 누르세요.\n"
            "3. 만약 프로젝트 칸에 'No Cloud Projects Available'이 뜨면,\n"
            "   그 칸을 눌러 '프로젝트 만들기'로 아무 이름(예: AriPet)이나\n"
            "   먼저 만든 뒤 선택해야 '키 만들기' 버튼이 켜집니다.\n"
            "4. 생성된 키를 복사한 뒤 아래 '붙여넣기' 버튼을 누르세요."
        )
        tk.Label(
            frame, text=guide, font=("맑은 고딕", 9), justify="left", anchor="w"
        ).pack(fill="x", pady=(0, 10))

        link_row = tk.Frame(frame)
        link_row.pack(fill="x", pady=(0, 12))

        url = "https://aistudio.google.com/apikey"
        link = tk.Label(
            link_row,
            text="👉 1) API 키 발급 페이지 열기",
            fg="#1a73e8",
            cursor="hand2",
            font=("맑은 고딕", 9, "underline"),
            anchor="w",
        )
        link.pack(side="left")
        link.bind("<Button-1>", lambda e: webbrowser.open(url))

        proj_url = "https://aistudio.google.com/projects"
        proj_link = tk.Label(
            link_row,
            text="👉 2) 프로젝트가 안 만들어질 때 열기",
            fg="#5f6368",
            cursor="hand2",
            font=("맑은 고딕", 8, "underline"),
            anchor="w",
        )
        proj_link.pack(side="right")
        proj_link.bind("<Button-1>", lambda e: webbrowser.open(proj_url))

        input_row = tk.Frame(frame)
        input_row.pack(fill="x", pady=(0, 6))

        key_var = tk.StringVar(value=self._get_active_api_key())
        entry = tk.Entry(input_row, textvariable=key_var, show="*", width=36, font=("맑은 고딕", 9))
        entry.pack(side="left", fill="x", expand=True)
        entry.focus_set()

        def paste_clipboard():
            try:
                text = win.clipboard_get().strip()
                key_var.set(text)
            except tk.TclError:
                pass

        tk.Button(input_row, text="붙여넣기", command=paste_clipboard, padx=8).pack(
            side="left", padx=(6, 0)
        )

        show_var = tk.BooleanVar(value=False)
        tk.Checkbutton(
            frame,
            text="입력한 키 보이기",
            variable=show_var,
            command=lambda: entry.config(show="" if show_var.get() else "*"),
            anchor="w",
        ).pack(fill="x", pady=(0, 10))

        status_lbl = tk.Label(frame, text="", fg="#d93025", font=("맑은 고딕", 8), anchor="w")
        status_lbl.pack(fill="x", pady=(0, 8))

        btn_row = tk.Frame(frame)
        btn_row.pack(fill="x")

        save_btn = tk.Button(
            btn_row,
            text="저장하고 시작하기",
            bg="#1a73e8",
            fg="white",
            padx=12,
        )

        def on_skip():
            self.conf["ai_setup_skipped"] = True
            save_conf(self.conf)
            win.destroy()

        def on_save():
            key = key_var.get().strip()
            if not key:
                status_lbl.config(text="API 키를 입력해 주세요.", fg="#d93025")
                return

            save_btn.config(state="disabled", text="연결 확인 중...")
            status_lbl.config(text="Gemini API 키가 정상 작동하는지 확인하고 있어요...", fg="#5f6368")

            def verify_worker():
                try:
                    test_client = genai.Client(api_key=key)
                    test_client.models.generate_content(
                        model=GEMINI_MODEL,
                        contents="안녕",
                        config=types.GenerateContentConfig(max_output_tokens=1),
                    )
                    ok, err_msg = True, ""
                except Exception as e:
                    ok, err_msg = False, str(e)

                def finish():
                    if not win.winfo_exists():
                        return
                    if ok:
                        self._save_active_api_key(key)
                        self._init_gemini()
                        win.destroy()
                        self.say_text("Gemini 연결 확인 완료! 우클릭으로 말을 걸어봐!")
                    else:
                        save_btn.config(state="normal", text="저장하고 시작하기")
                        lower = err_msg.lower()
                        if "api_key_invalid" in lower or "api key not valid" in lower or "400" in lower or "403" in lower:
                            msg = "유효하지 않은 API 키입니다. 복사한 키를 다시 확인해 주세요."
                        elif "429" in lower or "quota" in lower or "resource_exhausted" in lower:
                            msg = "사용량 한도(Quota)에 도달한 키입니다. 잠시 후 다시 시도해 주세요."
                        else:
                            msg = f"연결에 실패했어요: {err_msg[:80]}"
                        status_lbl.config(text=msg, fg="#d93025")

                self.root.after(0, finish)

            threading.Thread(target=verify_worker, daemon=True).start()

        save_btn.config(command=on_save)
        tk.Button(btn_row, text="나중에 하기", command=on_skip, padx=10).pack(side="left")
        save_btn.pack(side="right")

        win.update_idletasks()
        w, h = win.winfo_width(), win.winfo_height()
        x = (win.winfo_screenwidth() - w) // 2
        y = (win.winfo_screenheight() - h) // 2
        win.geometry(f"+{x}+{y}")

    def ask_ai(self):
        if self.hidden:
            self.show()
        if not HAS_GENAI:
            self.open_package_install_dialog(GENAI_ERR)
            return
        if self.ai_chat is None:
            self.open_api_setup_dialog()
            return

        prompt = simpledialog.askstring(
            f"{self.name}에게 물어보기",
            "무엇을 도와드릴까요? (질문, 일정 등록 등)",
            parent=self.root,
        )
        if not prompt or not prompt.strip():
            return

        self.say_text("생각 중이야...")

        def worker():
            try:
                now_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M (%A)")
                res = self.ai_chat.send_message(f"[현재 시각: {now_str}]\n{prompt.strip()}")
                reply = (res.text or "응답이 비어 있어요.").strip()
            except Exception as e:
                reply = f"오류가 났어: {e}"
            if len(reply) > 120:
                self.root.after(0, lambda r=reply: self.show_notice_card(f"{self.name}의 답변", r))
            else:
                self.root.after(0, lambda r=reply: self.say_text(r))

        threading.Thread(target=worker, daemon=True).start()

    def show_notice_card(self, title, body):
        self.say_text(title)
        card = tk.Toplevel(self.root)
        card.title(title)
        card.attributes("-topmost", True)
        card.resizable(False, False)

        frame = tk.Frame(card, bg="#ffffff", padx=14, pady=12, bd=1, relief="solid")
        frame.pack(fill="both", expand=True)

        tk.Label(frame, text=f"🔔 {title}", font=("맑은 고딕", 10, "bold"), bg="#ffffff", anchor="w").pack(fill="x")
        tk.Label(
            frame, text=body, font=("맑은 고딕", 9), bg="#ffffff",
            justify="left", wraplength=300, anchor="w"
        ).pack(fill="x", pady=(6, 10))
        tk.Button(frame, text="확인", command=card.destroy, padx=10).pack(anchor="e")

        card.update_idletasks()
        sw, sh = card.winfo_screenwidth(), card.winfo_screenheight()
        w, h = card.winfo_width(), card.winfo_height()
        card.geometry(f"+{sw - w - 24}+{sh - h - 60}")

    # ---------- Google 계정 연동 (Gmail / Calendar) ----------
    def _find_credentials_path(self):
        p1 = os.path.join(CONF_DIR, "credentials.json")
        if os.path.exists(p1):
            return p1
        p2 = os.path.join(app_dir(), "credentials.json")
        if os.path.exists(p2):
            return p2
        return None

    def get_google_creds(self, interactive=False, force_new=False):
        if not HAS_GOOGLE_AUTH:
            return None
        email = self._current_email()
        token_path = self._token_path_for(email)
        if not os.path.exists(token_path) and email:
            token_path = self._token_path_for("")
        cred_path = self._find_credentials_path()
        creds = None

        if not force_new and os.path.exists(token_path):
            try:
                creds = Credentials.from_authorized_user_file(token_path, GOOGLE_SCOPES)
            except Exception:
                creds = None

        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
                os.makedirs(CONF_DIR, exist_ok=True)
                with open(token_path, "w", encoding="utf-8") as f:
                    f.write(creds.to_json())
            except Exception:
                creds = None

        if force_new or not creds or not creds.valid:
            if not interactive or not cred_path:
                return None
            flow = InstalledAppFlow.from_client_secrets_file(cred_path, GOOGLE_SCOPES)
            creds = flow.run_local_server(port=0, prompt="select_account")
            try:
                gmail = build("gmail", "v1", credentials=creds)
                profile = gmail.users().getProfile(userId="me").execute()
                email = profile.get("emailAddress", "")
            except Exception:
                email = ""
            if email:
                self.conf["current_google_email"] = email
                save_conf(self.conf)
            save_path = self._token_path_for(email)
            os.makedirs(CONF_DIR, exist_ok=True)
            with open(save_path, "w", encoding="utf-8") as f:
                f.write(creds.to_json())

        return creds

    def login_google_async(self, force_new=True):
        self.say_text("브라우저에서 Google 계정 로그인을 진행해 줘!")

        def worker():
            try:
                creds = self.get_google_creds(interactive=True, force_new=force_new)
                ok = creds is not None
            except Exception:
                ok = False

            def after_login():
                if not ok:
                    self.say_text("Google 로그인에 실패했어.")
                    return
                self._init_gemini()
                self.build_menu()
                email = self._current_email()
                if self._get_active_api_key():
                    self.say_text(f"{email or 'Google'} 계정 연결 완료!")
                else:
                    self.say_text(f"{email or 'Google'} 계정의 Gemini API 키를 입력해 줘!")
                    self.open_api_setup_dialog()

            self.root.after(0, after_login)

        threading.Thread(target=worker, daemon=True).start()

    def open_google_setup_dialog(self):
        if not HAS_GOOGLE_AUTH:
            self.open_package_install_dialog(GOOGLE_AUTH_ERR)
            return
        if self._google_win and self._google_win.winfo_exists():
            self._google_win.lift()
            self._google_win.focus_force()
            return

        win = tk.Toplevel(self.root)
        self._google_win = win
        win.title(f"{self.name} - Google 계정 연동 (2단계)")
        win.resizable(False, False)
        win.attributes("-topmost", True)

        frame = tk.Frame(win, padx=18, pady=16)
        frame.pack(fill="both", expand=True)

        tk.Label(
            frame,
            text="Gmail 요약 · 캘린더 알림을 위한 Google 연동",
            font=("맑은 고딕", 11, "bold"),
            anchor="w",
        ).pack(fill="x", pady=(0, 8))

        why_text = (
            "Gemini API 키만으로는 개인 이메일·일정에 접근할 수 없어\n"
            "Google 로그인용 앱 인증 파일(credentials.json)이 1회 필요합니다.\n\n"
            "1. 아래 링크(Google Cloud Console)에서 프로젝트를 선택/생성하세요.\n"
            "2. '라이브러리'에서 Gmail API와 Google Calendar API를 '사용'으로 켜세요.\n"
            "3. '사용자 인증 정보' → '+ 사용자 인증 정보 만들기' → 'OAuth 클라이언트 ID'\n"
            "   (유형: 데스크톱 앱)를 만든 뒤 JSON 파일을 다운로드하세요.\n"
            "4. 아래 'credentials.json 불러오기'로 파일을 선택하면 로그인할 수 있어요.\n"
            "   (친구에게는 이 파일을 exe와 함께 주면 바로 로그인 버튼만 누르면 됩니다.)"
        )
        tk.Label(
            frame, text=why_text, font=("맑은 고딕", 9),
            justify="left", fg="#3c4043", anchor="w"
        ).pack(fill="x", pady=(0, 10))

        console_url = "https://console.cloud.google.com/apis/credentials"
        link = tk.Label(
            frame,
            text="👉 Google Cloud Console 열기 (Gmail · Calendar API 켜고 데스크톱 OAuth JSON 받기)",
            fg="#1a73e8",
            cursor="hand2",
            font=("맑은 고딕", 9, "underline"),
            anchor="w",
        )
        link.pack(fill="x", pady=(0, 12))
        link.bind("<Button-1>", lambda e: webbrowser.open(console_url))

        cred_dest = os.path.join(CONF_DIR, "credentials.json")
        status_lbl = tk.Label(frame, font=("맑은 고딕", 9), anchor="w")
        status_lbl.pack(fill="x", pady=(0, 10))

        login_btn = tk.Button(
            frame,
            text="Google 계정으로 로그인",
            bg="#1a73e8",
            fg="white",
            padx=12,
        )

        def refresh_status():
            if self._find_credentials_path():
                status_lbl.config(text="✅ 앱 인증 파일(credentials.json) 준비 완료!", fg="#188038")
                login_btn.config(state="normal")
            else:
                status_lbl.config(text="⚠️ 아직 credentials.json 파일이 없습니다.", fg="#d93025")
                login_btn.config(state="disabled")

        def pick_credentials():
            path = filedialog.askopenfilename(
                title="credentials.json 파일 선택",
                filetypes=[("JSON 파일", "*.json")],
                parent=win,
            )
            if not path:
                return
            os.makedirs(CONF_DIR, exist_ok=True)
            shutil.copy2(path, cred_dest)
            refresh_status()

        def do_login():
            win.destroy()
            self.login_google_async()

        login_btn.config(command=do_login)

        btn_row = tk.Frame(frame)
        btn_row.pack(fill="x")
        tk.Button(btn_row, text="credentials.json 불러오기", command=pick_credentials, padx=10).pack(side="left")
        login_btn.pack(side="right")

        refresh_status()

        win.update_idletasks()
        w, h = win.winfo_width(), win.winfo_height()
        x = (win.winfo_screenwidth() - w) // 2
        y = (win.winfo_screenheight() - h) // 2
        win.geometry(f"+{x}+{y}")

    def _summarize_email(self, sender, subject, body):
        prompt = (
            f"발신자: {sender}\n"
            f"제목: {subject}\n"
            f"내용:\n{body}\n\n"
            "위 이메일의 핵심 용건과 내가 해야 할 행동(답장/확인 등)을 한국어로 2~3줄로 아주 간결하게 요약해 줘."
        )
        res = self.ai_client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
        )
        return f"보낸사람: {sender}\n\n{(res.text or '').strip()}"

    def check_gmail_api(self):
        creds = self.get_google_creds(interactive=False)
        if not creds or not self.ai_client:
            return
        try:
            gmail = build("gmail", "v1", credentials=creds)
            res = gmail.users().messages().list(userId="me", q="is:unread in:inbox", maxResults=5).execute()
            messages = res.get("messages", [])
            if not messages:
                return

            # 최초 실행 시 기존 안 읽은 메일은 기준점으로 기록만 하고 알림 생략
            if "seen_gmail_ids" not in self.conf:
                self.conf["seen_gmail_ids"] = [m["id"] for m in messages]
                save_conf(self.conf)
                return

            seen_ids = set(self.conf.get("seen_gmail_ids", []))
            new_msgs = [m for m in messages if m["id"] not in seen_ids]
            if not new_msgs:
                return

            for m in new_msgs[:3]:
                detail = gmail.users().messages().get(userId="me", id=m["id"], format="full").execute()
                headers = {h["name"]: h["value"] for h in detail["payload"].get("headers", [])}
                subject = headers.get("Subject", "(제목 없음)")
                sender = headers.get("From", "")
                snippet = detail.get("snippet", "")

                summary = self._summarize_email(sender, subject, snippet)
                self.root.after(0, lambda t=f"새 메일: {subject[:20]}", s=summary: self.show_notice_card(t, s))
                seen_ids.add(m["id"])

            self.conf["seen_gmail_ids"] = list(seen_ids)[-50:]
            save_conf(self.conf)
        except Exception as e:
            print("Gmail API 오류:", e)

    def check_calendar_upcoming(self):
        creds = self.get_google_creds(interactive=False)
        if not creds:
            return
        try:
            cal = build("calendar", "v3", credentials=creds)
            now = datetime.datetime.now(datetime.timezone.utc)
            end = now + datetime.timedelta(minutes=12)
            events = (
                cal.events()
                .list(
                    calendarId="primary",
                    timeMin=now.isoformat(),
                    timeMax=end.isoformat(),
                    singleEvents=True,
                    orderBy="startTime",
                )
                .execute()
                .get("items", [])
            )

            alerted = set(self.conf.get("alerted_event_ids", []))
            for ev in events:
                ev_id = ev["id"]
                if ev_id in alerted:
                    continue
                start_str = ev["start"].get("dateTime")
                if not start_str:
                    continue
                start_dt = datetime.datetime.fromisoformat(start_str)
                diff_min = int((start_dt - datetime.datetime.now(start_dt.tzinfo)).total_seconds() // 60)
                if 0 <= diff_min <= 10:
                    title = ev.get("summary", "일정")
                    msg = f"'{title}' 시작 {diff_min}분 전이에요!\n시간: {start_dt.strftime('%H:%M')}"
                    self.root.after(0, lambda t=f"회의 알림: {title}", b=msg: self.show_notice_card(t, b))
                    alerted.add(ev_id)

            self.conf["alerted_event_ids"] = list(alerted)[-100:]
            save_conf(self.conf)
        except Exception as e:
            print("캘린더 조회 오류:", e)

    def add_calendar_event(self, title: str, start_iso: str, end_iso: str, description: str = "") -> str:
        """구글 캘린더에 새 일정을 등록합니다. start_iso/end_iso 예: '2026-12-07T15:00:00+09:00'"""
        creds = self.get_google_creds(interactive=False)
        if not creds:
            return "Google 계정이 로그인되어 있지 않습니다. 메뉴에서 Google 계정 연동을 먼저 진행해 주세요."
        try:
            cal = build("calendar", "v3", credentials=creds)
            body = {
                "summary": title,
                "description": description,
                "start": {"dateTime": start_iso, "timeZone": "Asia/Seoul"},
                "end": {"dateTime": end_iso, "timeZone": "Asia/Seoul"},
            }
            created = cal.events().insert(calendarId="primary", body=body).execute()
            return f"'{created.get('summary')}' 일정을 캘린더에 등록했습니다."
        except Exception as e:
            return f"캘린더 등록 중 오류가 발생했습니다: {e}"

    # ---------- 매일/매주 조건부 실행 규칙 ----------
    def open_rules_dialog(self):
        if self._rules_win and self._rules_win.winfo_exists():
            self._rules_win.lift()
            self._rules_win.focus_force()
            return

        win = tk.Toplevel(self.root)
        self._rules_win = win
        win.title(f"{self.name} - 매일/매주 조건부 알림 규칙 (3단계)")
        win.resizable(False, False)
        win.attributes("-topmost", True)

        frame = tk.Frame(win, padx=16, pady=14)
        frame.pack(fill="both", expand=True)

        tk.Label(frame, text="등록된 자동 실행 규칙", font=("맑은 고딕", 10, "bold"), anchor="w").pack(fill="x")

        listbox = tk.Listbox(frame, width=56, height=6, font=("맑은 고딕", 9))
        listbox.pack(fill="x", pady=(4, 6))

        def refresh_list():
            listbox.delete(0, "end")
            for r in self.conf.get("auto_rules", []):
                state = "ON" if r.get("enabled", True) else "OFF"
                when = f"매일 {r['time']}" if r["cadence"] == "daily" else f"매주 {WEEKDAYS_KR[r['weekday']]} {r['time']}"
                listbox.insert("end", f"[{state}] {when} | {r['name']}")

        ctrl_row = tk.Frame(frame)
        ctrl_row.pack(fill="x", pady=(0, 12))

        def toggle_rule():
            sel = listbox.curselection()
            if not sel:
                return
            idx = sel[0]
            rules = self.conf.get("auto_rules", [])
            rules[idx]["enabled"] = not rules[idx].get("enabled", True)
            save_conf(self.conf)
            refresh_list()

        def delete_rule():
            sel = listbox.curselection()
            if not sel:
                return
            rules = self.conf.get("auto_rules", [])
            rules.pop(sel[0])
            save_conf(self.conf)
            refresh_list()

        def test_rule():
            sel = listbox.curselection()
            if not sel:
                return
            rule = self.conf["auto_rules"][sel[0]]
            self.say_text(f"'{rule['name']}' 테스트 중...")
            threading.Thread(target=self.execute_auto_rule, args=(rule, True), daemon=True).start()

        tk.Button(ctrl_row, text="켜기/끄기", command=toggle_rule, padx=8).pack(side="left")
        tk.Button(ctrl_row, text="삭제", command=delete_rule, padx=8).pack(side="left", padx=6)
        tk.Button(ctrl_row, text="지금 테스트 실행", command=test_rule, padx=8).pack(side="right")

        tk.Label(frame, text="새 규칙 추가", font=("맑은 고딕", 10, "bold"), anchor="w").pack(fill="x", pady=(4, 4))

        name_var = tk.StringVar()
        cadence_var = tk.StringVar(value="daily")
        weekday_var = tk.StringVar(value="월")
        time_var = tk.StringVar(value="09:00")
        source_var = tk.StringVar(value="gmail_and_calendar")
        url_var = tk.StringVar()
        cond_var = tk.StringVar(value="긴급한 메일이나 오늘 중요 일정이 있을 때만 알려줘")

        tk.Label(frame, text="규칙 이름", font=("맑은 고딕", 9), anchor="w").pack(fill="x")
        tk.Entry(frame, textvariable=name_var).pack(fill="x", pady=(0, 6))

        when_row = tk.Frame(frame)
        when_row.pack(fill="x", pady=(0, 6))
        tk.Radiobutton(when_row, text="매일", variable=cadence_var, value="daily").pack(side="left")
        tk.Radiobutton(when_row, text="매주", variable=cadence_var, value="weekly").pack(side="left")
        tk.OptionMenu(when_row, weekday_var, *WEEKDAYS_KR).pack(side="left", padx=4)
        tk.Label(when_row, text="시각(HH:MM):").pack(side="left", padx=(8, 2))
        tk.Entry(when_row, textvariable=time_var, width=7).pack(side="left")

        src_row = tk.Frame(frame)
        src_row.pack(fill="x", pady=(0, 6))
        tk.Label(src_row, text="정보 출처:", font=("맑은 고딕", 9)).pack(side="left")
        for label_t, val in [("Gmail+캘린더", "gmail_and_calendar"), ("Gmail만", "gmail"), ("캘린더만", "calendar"), ("웹URL", "url")]:
            tk.Radiobutton(src_row, text=label_t, variable=source_var, value=val).pack(side="left")

        tk.Label(frame, text="웹 URL (출처가 웹URL일 때만 입력)", font=("맑은 고딕", 8), fg="#5f6368", anchor="w").pack(fill="x")
        tk.Entry(frame, textvariable=url_var).pack(fill="x", pady=(0, 6))

        tk.Label(frame, text="알림 조건 (Gemini가 이 조건에 맞을 때만 알림을 띄웁니다)", font=("맑은 고딕", 9), anchor="w").pack(fill="x")
        tk.Entry(frame, textvariable=cond_var).pack(fill="x", pady=(0, 10))

        def add_rule():
            name = name_var.get().strip()
            hhmm = time_var.get().strip()
            cond = cond_var.get().strip()
            if not (name and hhmm and cond):
                return
            rules = self.conf.setdefault("auto_rules", [])
            rules.append({
                "id": str(int(time.time() * 1000)),
                "name": name,
                "cadence": cadence_var.get(),
                "weekday": WEEKDAYS_KR.index(weekday_var.get()),
                "time": hhmm,
                "source": source_var.get(),
                "url": url_var.get().strip(),
                "condition": cond,
                "enabled": True,
            })
            save_conf(self.conf)
            name_var.set("")
            refresh_list()

        tk.Button(frame, text="규칙 추가", command=add_rule, bg="#1a73e8", fg="white", padx=12).pack(anchor="e")
        refresh_list()

    def evaluate_with_gemini(self, task_name, raw_data, condition_rule):
        if not self.ai_client:
            return None
        prompt = (
            f"작업명: {task_name}\n"
            f"알림 조건: {condition_rule}\n"
            f"수집된 데이터:\n{raw_data}\n\n"
            "위 데이터가 알림 조건에 맞는지 판단하고, 조건에 맞으면 한국어로 2~3줄 핵심 요약을 작성해.\n"
            '반드시 JSON으로만 답해: {"notify": true 또는 false, "title": "짧은 제목", "summary": "요약 내용"}'
        )
        res = self.ai_client.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
        return json.loads(res.text)

    def _collect_rule_data(self, rule):
        src = rule.get("source", "gmail_and_calendar")
        chunks = []

        if src in ("gmail", "gmail_and_calendar"):
            creds = self.get_google_creds(interactive=False)
            if creds:
                gmail = build("gmail", "v1", credentials=creds)
                res = gmail.users().messages().list(userId="me", q="is:unread", maxResults=5).execute()
                for m in res.get("messages", []):
                    d = gmail.users().messages().get(
                        userId="me", id=m["id"], format="metadata",
                        metadataHeaders=["From", "Subject"],
                    ).execute()
                    hdrs = {h["name"]: h["value"] for h in d["payload"].get("headers", [])}
                    chunks.append(
                        f"[메일] 보낸이:{hdrs.get('From', '')} / 제목:{hdrs.get('Subject', '')} / 요약:{d.get('snippet', '')}"
                    )

        if src in ("calendar", "gmail_and_calendar"):
            creds = self.get_google_creds(interactive=False)
            if creds:
                cal = build("calendar", "v3", credentials=creds)
                now = datetime.datetime.now(datetime.timezone.utc)
                end = now + datetime.timedelta(days=1)
                evs = (
                    cal.events()
                    .list(
                        calendarId="primary",
                        timeMin=now.isoformat(),
                        timeMax=end.isoformat(),
                        singleEvents=True,
                        orderBy="startTime",
                        maxResults=10,
                    )
                    .execute()
                    .get("items", [])
                )
                for ev in evs:
                    st = ev["start"].get("dateTime") or ev["start"].get("date")
                    chunks.append(f"[일정] {st} - {ev.get('summary', '제목 없음')}")

        if src == "url" and rule.get("url"):
            req = urllib.request.Request(rule["url"], headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                raw = resp.read().decode("utf-8", errors="replace")
                clean = re.sub(r"<[^>]+>", " ", raw)
                chunks.append(re.sub(r"\s+", " ", clean)[:3000])

        return "\n".join(chunks) if chunks else "수집된 데이터가 없습니다."

    def execute_auto_rule(self, rule, is_test=False):
        try:
            if not self.ai_client:
                if is_test:
                    self.root.after(0, lambda: self.say_text("먼저 Gemini API 키를 설정해 주세요."))
                return
            raw_data = self._collect_rule_data(rule)
            result = self.evaluate_with_gemini(rule["name"], raw_data, rule["condition"])
            if not result:
                return
            if result.get("notify"):
                self.root.after(0, lambda r=result: self.show_notice_card(r["title"], r["summary"]))
            elif is_test:
                self.root.after(0, lambda: self.say_text(f"'{rule['name']}': 조건에 해당 없음"))
        except Exception as e:
            if is_test:
                self.root.after(0, lambda err=e: self.say_text(f"규칙 실행 오류: {err}"))

    def start_assistant_loop(self):
        def loop_worker():
            last_run = {}
            tick = 0
            while self.alive:
                now = datetime.datetime.now()
                today_str = now.strftime("%Y-%m-%d")
                hhmm = now.strftime("%H:%M")

                if tick % 2 == 0:
                    self.check_gmail_api()
                    self.check_calendar_upcoming()

                for rule in list(self.conf.get("auto_rules", [])):
                    if not rule.get("enabled", True):
                        continue
                    if rule.get("time") != hhmm:
                        continue
                    if rule.get("cadence") == "weekly" and rule.get("weekday") != now.weekday():
                        continue
                    if last_run.get(rule["id"]) == today_str:
                        continue

                    last_run[rule["id"]] = today_str
                    threading.Thread(target=self.execute_auto_rule, args=(rule,), daemon=True).start()

                tick += 1
                time.sleep(30)

        threading.Thread(target=loop_worker, daemon=True).start()

    # ---------- 이미지 ----------
    def load_pet_images(self):
        S = self.S
        faces_right = IMAGES_FACE_RIGHT != bool(self.conf.get("faces_left"))
        self.imgs, warn = load_images(S, faces_right)
        if self.imgs:
            iw = max(v["w"] for v in self.imgs.values() if isinstance(v, dict))
            ih = self.imgs["walk1"]["h"]
            self.W = int(max(280 * S, iw + 130 * S))
            self.H = int(max(250 * S, ih + 150 * S))
            self.head_top = ih / S
            self.half_w = iw / 2 / S
        else:
            self.W, self.H = int(280 * S), int(240 * S)
            self.head_top, self.half_w = 82, 36
        return warn

    def reload_images(self, msg=None):
        warn = self.load_pet_images()
        if self.tray:
            try:
                self.tray.icon = make_tray_image()
            except Exception:
                pass
        self.cv.config(width=self.W, height=self.H)
        self.y = self.B - self.H
        self.x = min(max(self.L, self.x), max(self.L, self.R - self.W))
        self.root.geometry(f"{self.W}x{self.H}+{int(self.x)}+{int(self.y)}")
        self.say_text(warn or msg or "새 모습 어때요? 마음에 들어요?")

    def say_text(self, text):
        if self.hidden:
            self.show()
        self.msg, self.msg_t = text, 90 + len(text) * 3
        self.state = "cheer"
        if self.jump == 0:
            self.vy = 6.5

    def pick_image(self, slot):
        if self.hidden:
            self.show()
        label = dict(SLOTS)[slot]
        path = filedialog.askopenfilename(
            parent=self.root, title=f"{label} 그림 고르기",
            filetypes=[("그림 파일", "*.png *.webp *.gif *.jpg *.jpeg"), ("모든 파일", "*.*")])
        if not path:
            return
        try:
            from PIL import Image
            im = Image.open(path).convert("RGBA")
            if im.height > 600:   # 너무 큰 그림은 줄여서 저장
                im = im.resize((max(1, round(im.width * 600 / im.height)), 600), Image.LANCZOS)
            os.makedirs(USER_IMG_DIR, exist_ok=True)
            for ext in (".png", ".webp", ".gif", ".jpg", ".jpeg"):
                old = os.path.join(USER_IMG_DIR, slot + ext)
                if os.path.exists(old):
                    os.remove(old)
            im.save(os.path.join(USER_IMG_DIR, slot + ".png"))
        except Exception as e:
            self.say_text(f"그림을 읽지 못했어요: {e}")
            return
        self.reload_images()

    def reset_images(self):
        try:
            for f in os.listdir(USER_IMG_DIR):
                os.remove(os.path.join(USER_IMG_DIR, f))
        except Exception:
            pass
        self.reload_images("원래 모습으로 돌아왔어요!")

    def toggle_faces(self):
        self.conf["faces_left"] = not self.conf.get("faces_left")
        save_conf(self.conf)
        self.reload_images("방향을 바꿨어요!")

    def open_image_folder(self):
        try:
            os.makedirs(USER_IMG_DIR, exist_ok=True)
            os.startfile(USER_IMG_DIR)
        except Exception:
            pass

    # ---------- 메뉴 ----------
    def build_menu(self):
        m = self.menu
        m.delete(0, "end")
        m.add_command(label=f"{self.name}에게 물어보기 (AI)", command=self.ask_ai)
        m.add_command(label="매일/매주 알림 규칙 관리", command=self.open_rules_dialog)
        m.add_separator()
        m.add_command(label="응원해 줘", command=lambda: self.say("cheer"))
        m.add_command(label="웃긴 말 해 줘", command=lambda: self.say("joke"))
        m.add_command(label="안부 물어봐", command=lambda: self.say("checkin"))
        m.add_separator()
        ai_m = tk.Menu(m, tearoff=0)
        cur_email = self._current_email()
        if cur_email:
            ai_m.add_command(label=f"로그인됨: {cur_email}", state="disabled")
            ai_m.add_separator()
        ai_m.add_command(label="1단계: Gemini API 키 설정", command=self.open_api_setup_dialog)
        ai_m.add_command(label="2단계: Google 계정 로그인 / 전환", command=self.open_google_setup_dialog)
        m.add_cascade(label="AI 비서 설정", menu=ai_m)
        m.add_command(label="이름 바꾸기", command=self.rename)
        im = tk.Menu(m, tearoff=0)
        for slot, label in SLOTS:
            im.add_command(label=f"{label} 그림 고르기...", command=lambda s=slot: self.pick_image(s))
        im.add_separator()
        self.faces_var = tk.BooleanVar(value=bool(self.conf.get("faces_left")))
        im.add_checkbutton(label="넣은 그림이 왼쪽을 보고 있어요", variable=self.faces_var,
                           command=self.toggle_faces)
        im.add_command(label="기본 그림으로 돌아가기", command=self.reset_images)
        im.add_command(label="그림 저장 폴더 열기", command=self.open_image_folder)
        m.add_cascade(label="이미지 바꾸기", menu=im)
        m.add_command(label="숨기기 (트레이 아이콘으로 다시 보기)", command=self.hide)
        m.add_command(label=f"잘 가, {call_name(self.name)} (종료)", command=self.quit)

    def popup(self, e):
        self.menu.tk_popup(e.x_root, e.y_root)

    # ---------- 말하기 ----------
    def say(self, kind="cheer"):
        if self.hidden:
            self.show()
        if kind == "checkin":
            text = checkin_line()
        else:
            pool = CHEERS if kind == "cheer" else JOKES
            choices = [m for m in pool if m != self.last.get(kind)] or pool
            text = random.choice(choices)
        self.last[kind] = text
        self.msg = text
        self.msg_t = 90 + len(text) * 3
        self.state = "cheer"
        if self.jump == 0:
            self.vy = 6.5
        if kind != "checkin":
            ch, col = ("♥", HEART) if kind == "cheer" else ("✦", SPARK)
            hc = 0 if self.imgs else self.facing * 4
            for _ in range(5):
                side = random.choice((-1, 1))
                self.parts.append([hc + side * (self.half_w + random.uniform(8, 30)),
                                   self.head_top * 0.75 + random.uniform(0, 25),
                                   random.uniform(0, 6.28), random.randint(40, 65), ch, col])

    def rename(self):
        if self.hidden:
            self.show()
        new = simpledialog.askstring(
            "이름 바꾸기", "새 이름을 입력하세요 (비우면 원래대로):",
            initialvalue=self.name, parent=self.root)
        if new is None:
            return
        new = new.strip()[:12]
        if new:
            self.conf["name"] = new
        else:
            self.conf.pop("name", None)
        save_conf(self.conf)
        self.name = self.conf.get("name") or read_name_file() or DEFAULT_NAME
        self.root.title(self.name)
        self.build_menu()
        if self.tray:
            try:
                self.tray.title = f"{self.name} - 데스크톱 펫"
            except Exception:
                pass
            self.refresh_tray()
        self.msg, self.msg_t = f"이제 제 이름은 {iyeyo(self.name)}!", 120
        self.state = "cheer"
        if self.jump == 0:
            self.vy = 6.5

    # ---------- 트레이 ----------
    def start_tray(self):
        try:
            import pystray
        except Exception:
            return  # pystray가 없으면 트레이 없이 실행 (우클릭 메뉴로 종료)
        M = pystray.MenuItem
        post = lambda fn: (lambda icon, item: self.q.put(fn))
        menu = pystray.Menu(
            M(lambda item: f"{self.name} 보이기" if self.hidden else f"{self.name} 숨기기",
              post(self.toggle_hidden), default=True),
            M(f"{self.name}에게 물어보기 (AI)", post(self.ask_ai)),
            M("응원해 줘", post(lambda: self.say("cheer"))),
            M("이름 바꾸기", post(self.rename)),
            M("이미지 바꾸기", pystray.Menu(
                *[M(f"{label} 그림 고르기...", post(lambda s=slot: self.pick_image(s)))
                  for slot, label in SLOTS],
                pystray.Menu.SEPARATOR,
                M("기본 그림으로 돌아가기", post(self.reset_images)))),
            pystray.Menu.SEPARATOR,
            M("PC 켤 때 자동 실행", post(self.toggle_autostart),
              checked=lambda item: self.autostart),
            pystray.Menu.SEPARATOR,
            M("종료", post(self.quit)),
        )
        try:
            self.tray = pystray.Icon(APP_ID, make_tray_image(), f"{self.name} - 데스크톱 펫", menu)
            threading.Thread(target=self.tray.run, daemon=True).start()
        except Exception:
            self.tray = None

    def hide(self):
        if not self.tray:  # 트레이가 없으면 다시 꺼낼 방법이 없으므로 숨기지 않음
            self.msg, self.msg_t = "트레이 아이콘이 없어서 숨을 수 없어요.\n(pip install pystray)", 150
            return
        self.hidden = True
        self.root.withdraw()
        self.refresh_tray()

    def show(self):
        self.hidden = False
        self.root.deiconify()
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.refresh_tray()

    def toggle_hidden(self):
        self.show() if self.hidden else self.hide()

    def toggle_autostart(self):
        self.autostart = not self.autostart
        set_autostart(self.autostart)
        self.conf["autostart"] = self.autostart
        save_conf(self.conf)
        self.refresh_tray()

    def refresh_tray(self):
        if self.tray:
            try:
                self.tray.update_menu()
            except Exception:
                pass

    def quit(self):
        self.alive = False
        if self.tray:
            try:
                self.tray.stop()
            except Exception:
                pass
        self.root.destroy()

    # ---------- 움직임 ----------
    def loop(self):
        while not self.q.empty():
            try:
                self.q.get_nowait()()
            except Exception:
                pass
        if not self.alive:
            return
        if self.hidden:
            self.root.after(150, self.loop)
            return
        S = self.S
        self.t += 1
        mx, my = self.root.winfo_pointerxy()
        cx = self.x + self.W / 2
        hy = self.y + self.H - (8 + self.head_top * 0.6) * S
        near = math.hypot(mx - cx, my - hy) < 230 * S

        if self.state == "cheer":
            self.facing = 1 if mx >= cx else -1
            if self.msg_t <= 0 and self.jump == 0:
                self.state = "look" if near else "walk"
                self.timer = random.randint(120, 360)
        elif near:
            self.state = "look"
            self.facing = 1 if mx >= cx else -1
        else:
            if self.state == "look":
                self.state, self.timer = "walk", random.randint(120, 360)
            self.timer -= 1
            if self.timer <= 0:
                if random.random() < 0.65:
                    self.state, self.timer = "walk", random.randint(150, 500)
                    if random.random() < 0.35:
                        self.facing *= -1
                else:
                    self.state, self.timer = "sit", random.randint(90, 240)
            if self.state == "walk":
                self.phase += 0.28
                self.x += self.facing * WALK_SPEED * S
                if self.x < self.L:
                    self.x, self.facing = self.L, 1
                elif self.x > self.R - self.W:
                    self.x, self.facing = self.R - self.W, -1

        self.wag += {"cheer": 0.5, "look": 0.25, "walk": 0.18}.get(self.state, 0.08)
        if self.vy or self.jump > 0:
            self.jump += self.vy
            self.vy -= 0.7
            if self.jump <= 0:
                self.jump, self.vy = 0.0, 0.0
                self.squash = 0.22          # 착지할 때 말랑하게 찌그러짐
        self.squash *= 0.82
        if self.msg_t > 0:
            self.msg_t -= 1
        for p in self.parts:
            p[1] += 1.3
            p[2] += 0.15
            p[3] -= 1
        self.parts = [p for p in self.parts if p[3] > 0]
        if self.blink > 0:
            self.blink -= 1
        elif random.random() < 0.01:
            self.blink = 6

        self.draw(mx, my)
        if self.t % 90 == 0:
            self.root.attributes("-topmost", True)
        self.root.geometry(f"+{int(self.x)}+{int(self.y)}")
        self.root.after(33, self.loop)

    # ---------- 그리기 도우미 (좌우 반전 지원) ----------
    def P(self, x, y):
        return (self.cx + self.f * x * self.S, self.gy + (y - self.jump) * self.S)

    def pts(self, c):
        out = []
        for i in range(0, len(c), 2):
            out.extend(self.P(c[i], c[i + 1]))
        return out

    def oval(self, x1, y1, x2, y2, **kw):
        a, b = self.P(x1, y1), self.P(x2, y2)
        self.cv.create_oval(min(a[0], b[0]), min(a[1], b[1]),
                            max(a[0], b[0]), max(a[1], b[1]), **kw)

    def poly(self, c, **kw):
        self.cv.create_polygon(self.pts(c), **kw)

    def line(self, c, **kw):
        self.cv.create_line(self.pts(c), capstyle=tk.ROUND, joinstyle=tk.ROUND, **kw)

    # ---------- 그리기 ----------
    def draw(self, mx, my):
        cv, S = self.cv, self.S
        cv.delete("all")
        self.cx, self.gy, self.f = self.W / 2, self.H - 8 * S, self.facing
        st = self.state

        if self.imgs:
            key = ("walk1" if int(self.phase / 1.6) % 2 == 0 else "walk2") if st == "walk" else st
            lift = abs(math.sin(self.phase)) * 2 if st == "walk" else 0
            cv.create_image(self.cx, self.gy - (self.jump + lift) * S,
                            image=self.imgs[key][self.f], anchor="s")
            self.draw_extras(0)
            return
        self.draw_blob(mx, my)
        self.draw_extras(4)

    def draw_blob(self, mx, my):
        S, st = self.S, self.state
        lw = 2.2 * S
        happy, perk = st == "cheer", st in ("look", "cheer")

        wob = math.sin(self.phase * 2) * 0.05 if st == "walk" else 0
        breathe = math.sin(self.t * 0.08) * 0.025 if st == "sit" else 0
        sx = 1 + wob + self.squash * 0.7 - breathe
        sy = 1 - wob - self.squash + breathe
        if self.jump > 0:
            sx, sy = sx * 0.95, sy * 1.06
        lift = abs(math.sin(self.phase)) * 3 if st == "walk" else 0
        rx, ry = 34 * sx, 30 * sy
        cy = -4 - ry - lift

        for fx, off in ((-13, 0), (12, math.pi)):
            fl = max(0, math.sin(self.phase + off)) * 4 if st == "walk" else 0
            self.oval(fx - 8, -8 - fl, fx + 8, 0 - fl, fill=ORANGE_D, outline=LINE, width=lw)

        body = []
        for i in range(24):
            a = 2 * math.pi * i / 24
            x, y = rx * math.cos(a), cy - ry * math.sin(a)
            floor = -4 - lift
            if y > floor - 6:
                y = floor - 6 + (y - (floor - 6)) * 0.35
            body += [x, y]
        self.poly(body, fill=ORANGE, outline=LINE, width=lw, smooth=True)
        self.oval(-24 * sx, cy - ry * 0.75, -11 * sx, cy - ry * 0.38, fill=SHINE, outline="")

        top = cy - ry + 1
        sway = math.sin(self.wag) * (4 if perk else 2)
        self.line([-2, top, -1 + sway * 0.4, top - 7], fill=LEAF_D, width=2.5 * S, smooth=True)
        lx, ly = -1 + sway * 0.4, top - 7
        self.poly([lx, ly, lx + 6 + sway, ly - 9, lx + 15 + sway, ly - 7, lx + 8, ly - 1],
                  fill=LEAF, outline=LEAF_D, width=lw * 0.8, smooth=True)

        ey = cy - 4 * sy
        eyes = (3 * sx, 20 * sx)
        for ex in eyes:
            if happy:
                self.line([ex - 6, ey + 1, ex, ey - 5, ex + 6, ey + 1],
                          fill=LINE, width=2.8 * S, smooth=True)
                continue
            if self.blink:
                self.line([ex - 6, ey, ex, ey + 2.5, ex + 6, ey],
                          fill=LINE, width=2.8 * S, smooth=True)
                continue
            eh = 9 * (1.1 if perk else 1)
            self.oval(ex - 7, ey - eh, ex + 7, ey + eh, fill="white", outline=LINE, width=lw * 0.8)
            if perk:
                sxp, syp = self.P(ex, ey)
                dx, dy = mx - (self.x + sxp), my - (self.y + syp)
                d = math.hypot(dx, dy) or 1
                ox, oy = dx / d * 2.8 * self.f, dy / d * 3.2
            elif st == "sit":
                ox, oy = 0.5, 1.5
            else:
                ox, oy = 2.2, 0.5
            px, py = ex + ox, ey + oy
            self.oval(px - 4.3, py - 4.8, px + 4.3, py + 4.8, fill="#1E1410", outline="")
            self.oval(px - 1, py - 3.6, px + 1.6, py - 1, fill="white", outline="")

        mx0 = (eyes[0] + eyes[1]) / 2
        if perk or st == "sit":
            self.oval(eyes[0] - 13, ey + 8, eyes[0] - 4, ey + 13, fill=BLUSH, outline="")
            self.oval(eyes[1] + 4, ey + 8, eyes[1] + 13, ey + 13, fill=BLUSH, outline="")
        if happy:
            self.oval(mx0 - 5, ey + 9, mx0 + 5, ey + 17, fill=MOUTH, outline=LINE, width=lw * 0.8)
        else:
            self.line([mx0 - 4, ey + 11, mx0, ey + 14, mx0 + 4, ey + 11],
                      fill=LINE, width=lw * 0.9, smooth=True)

    def draw_extras(self, hx):
        cv, S, lw = self.cv, self.S, 2 * self.S
        for px, py, ph, life, ch, col in self.parts:
            size = -int((12 + min(life, 20) * 0.3) * S)
            cv.create_text(self.cx + (px + math.sin(ph) * 5) * S, self.gy - py * S,
                           text=ch, fill=col, font=("Segoe UI Symbol", size))

        if self.msg and self.msg_t > 0:
            bx, pad = self.W / 2, 11 * S
            bottom = self.gy - (self.head_top + 30) * S
            tid = cv.create_text(bx, bottom - pad, text=self.msg, width=int(205 * S),
                                 justify="center", anchor="s", fill="#3A2A1E",
                                 font=("Malgun Gothic", -int(15 * S), "bold"))
            x1, y1, x2, y2 = cv.bbox(tid)
            x1, y1, x2, y2 = x1 - pad, y1 - pad, x2 + pad, y2 + pad
            r = 12 * S
            cv.create_polygon([x1 + r, y1, x2 - r, y1, x2, y1, x2, y1 + r, x2, y2 - r, x2, y2,
                               x2 - r, y2, x1 + r, y2, x1, y2, x1, y2 - r, x1, y1 + r, x1, y1],
                              smooth=True, fill="white", outline=LINE, width=lw)
            tipx = self.cx + self.f * hx * S
            cv.create_polygon(bx - 8 * S, y2 - 1, bx + 8 * S, y2 - 1, tipx, y2 + 14 * S,
                              fill="white", outline=LINE, width=lw)
            cv.create_line(bx - 6.5 * S, y2 - 1, bx + 6.5 * S, y2 - 1, fill="white", width=3 * S)
            cv.tag_raise(tid)


if __name__ == "__main__":
    if not already_running():   # 이미 떠 있으면 하나 더 띄우지 않음
        Pet().root.mainloop()