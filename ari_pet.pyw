# -*- coding: utf-8 -*-
"""
데스크톱 펫 '아리' — 눈이 달린 작은 주황색 덩어리
- 다른 창 위에 항상 떠서 화면 아래(작업표시줄 바로 위)를 따라 걸어다님
- 마우스가 가까이 오면 마우스를 쳐다봄
- 클릭하면 폴짝 뛰면서 응원 한마디 (문구는 Claude가 썼어요)
- 우클릭 메뉴: 응원해 줘 / 웃긴 말 해 줘 / 안부 물어봐 / 이름 바꾸기 / 숨기기 / 종료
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

try:  # 고해상도 모니터에서 흐릿해지지 않도록
    import ctypes
    ctypes.windll.shcore.SetProcessDpiAwareness(1)
except Exception:
    pass

# ===== 설정 =====
DEFAULT_NAME = "아리"
IMAGE_DIR = "pet_images"      # 이미지 폴더 이름
PET_HEIGHT = 130              # 이미지 캐릭터 키 (픽셀, 100% 배율 기준)
IMAGES_FACE_RIGHT = True      # 넣은 이미지가 오른쪽을 보고 있으면 True
WALK_SPEED = 1.5              # 걷는 속도
APP_ID = "AriPet"
OLD_APP_IDS = ("KongiPet",)   # 예전 버전 자동 실행 등록은 정리

KEY = "#ff00fe"  # 투명 처리용 색 (화면에 안 보이고 클릭도 통과)
ORANGE, ORANGE_D, LINE = "#FF9A3C", "#E8772A", "#7A3A10"
SHINE, LEAF, LEAF_D = "#FFD3A1", "#6CC46F", "#2F7A3A"
BLUSH, MOUTH = "#FF7A7A", "#B23A2A"
HEART, SPARK = "#FF6B8A", "#FFC23C"

# ===== 대사 (Claude가 쓴 문구) =====
CHEERS = [
    "오늘도 여기까지 온 거, 진짜 대단해요!",
    "천천히 가도 괜찮아요. 멈추지만 않으면 돼요.",
    "물 한 잔 마시고 어깨 한번 쭉~ 펴요!",
    "한 문제 더 풀면 어제보다 한 걸음 앞이에요.",
    "실수해도 괜찮아요. 배우는 중이라는 증거예요.",
    "오늘 할 일 중에 딱 하나만 끝내도 성공!",
    "힘들면 잠깐 쉬어요. 저도 옆에서 쉴게요.",
    "지금 이 순간에도 실력이 쌓이고 있어요.",
    "생각보다 훨씬 잘하고 있어요. 진짜로요.",
    "오늘 고생 많았어요. 정말로요.",
    "작은 꾸준함이 결국 큰 차이를 만들어요.",
    "합격하는 그날까지 제가 아래에서 같이 걸을게요!",
    "집중 30분, 휴식 5분! 같이 해봐요.",
    "어려운 게 당연해요. 그래서 가치 있는 거예요.",
    "눈 한번 감았다 떠요. 자, 다시 출발!",
    "오늘의 나에게 박수 짝짝짝!",
    "걱정은 반으로, 자신감은 두 배로!",
    "포기하지 않는 사람이 결국 이겨요.",
    "벌써 이만큼이나 했어요? 대단해요!",
    "내일의 내가 오늘의 나에게 고마워할 거예요.",
    "잘 안 풀리는 날도 있는 거예요. 내일은 달라요.",
    "당신이 웃으면 저도 말랑말랑해져요!",
    "완벽 말고 완료! 일단 끝내는 게 이기는 거예요.",
    "지금 하는 고민, 나중엔 좋은 이야깃거리가 될 거예요.",
    "속도보다 방향! 잘 가고 있어요.",
    "오늘 하루도 버텨낸 당신, 꽤 멋져요.",
    "제가 보증해요. 당신은 해낼 사람이에요!",
    "숨 한번 크게 쉬고... 좋아요, 할 수 있어요!",
]

JOKES = [
    "제가 왜 주황색인지 알아요? 귤 먹다가 너무 몰입해서요.",
    "방금 화면 끝까지 걸어갔다 왔어요. 오늘 운동 끝!",
    "마우스랑 술래잡기 중인데 저 맨날 져요. 쟤 너무 빨라요.",
    "세상에서 제일 뜨거운 과일은? 천도복숭아!",
    "왕이 넘어지면? 킹콩!",
    "바나나가 웃으면? 바나나킥!",
    "저 다이어트 중이에요. 동그란 건 디자인이에요.",
    "작업표시줄 위가 제 산책로예요. 통행료는 클릭 한 번!",
    "제 꿈은 화면 맨 위까지 점프하는 거예요. 거의 다 왔어요. (아님)",
    "방금 픽셀 하나 밟았는데 아무도 몰라요. 쉿.",
    "창 닫을 때마다 저도 닫힐까 봐 살짝 긴장해요.",
    "제가 걸을 때 '총총' 소리 난다고 상상해 주세요. 총총총.",
    "커서한테 반할 뻔했어요. 너무 반짝여서.",
    "곰이 사람 되려면 마늘이 필요하죠. 저는 클릭 백 번이요.",
    "엑셀 칸 사이로 산책하다 길 잃을 뻔했어요.",
    "저 말랑해 보이죠? 실제로도 말랑해요. 만져 보진 못하겠지만.",
    "오늘 할 일: 걷기, 쳐다보기, 귀여워하기. 다 했어요!",
    "제 위에 난 잎은 장식 아니에요. 와이파이 안테나예요.",
]

CHECKINS = {
    "dawn": ["아직 안 자요? 내일의 나를 위해 조금만 일찍 자요.",
             "늦게까지 고생하네요. 눈 좀 쉬어 줘요.",
             "새벽엔 생각이 많아지죠. 오늘은 여기까지 해도 괜찮아요."],
    "morning": ["좋은 아침이에요! 아침은 챙겨 먹었어요?",
                "오늘 컨디션은 몇 점이에요? 10점 만점에!",
                "잘 잤어요? 오늘도 같이 힘내요."],
    "lunch": ["점심은 뭐 먹었어요? 맛있는 거였으면 좋겠다!",
              "밥 먹고 잠깐 걸었어요? 소화엔 산책이 최고래요."],
    "afternoon": ["오후엔 졸리죠? 스트레칭 한번 같이 해요.",
                  "물은 충분히 마셨어요?",
                  "지금 어깨 올라가 있죠? 툭 내려놔요."],
    "evening": ["오늘 하루 어땠어요? 정말 수고 많았어요.",
                "저녁은 먹었어요? 든든하게 챙겨 먹어요.",
                "오늘 제일 좋았던 순간이 뭐였어요?"],
    "any": ["요즘 잠은 잘 자요?",
            "오늘 웃은 일 하나만 떠올려 볼래요?",
            "요즘 마음은 좀 어때요? 무리하지 마요.",
            "오랜만에 좋아하는 노래 한 곡 들어 볼까요?"],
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


def call_name(name):        # 아리야 / 콩순아
    return name + ("아" if has_batchim(name) else "야")


def iyeyo(name):            # 아리예요 / 콩순이에요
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
            json.dump(conf, f, ensure_ascii=False)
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
    """트레이 아이콘: 눈 달린 주황 덩어리"""
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(30, 12), (40, 2), (48, 6), (40, 14)], fill=LEAF, outline=LEAF_D)
    d.ellipse((4, 12, 60, 62), fill=ORANGE, outline=LINE, width=3)
    for x in (22, 40):
        d.ellipse((x - 7, 26, x + 7, 44), fill="white", outline=LINE, width=2)
        d.ellipse((x - 3, 31, x + 5, 41), fill="black")
    return im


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
        root.protocol("WM_DELETE_WINDOW", self.quit)

        if warn:
            self.msg, self.msg_t = warn, 300
        root.geometry(f"{self.W}x{self.H}+{int(self.x)}+{int(self.y)}")
        root.after(30, self.loop)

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
        m.add_command(label="응원해 줘", command=lambda: self.say("cheer"))
        m.add_command(label="웃긴 말 해 줘", command=lambda: self.say("joke"))
        m.add_command(label="안부 물어봐", command=lambda: self.say("checkin"))
        m.add_separator()
        m.add_command(label="이름 바꾸기", command=self.rename)
        im = tk.Menu(m, tearoff=0)
        for slot, label in SLOTS:
            im.add_command(label=f"{label} 그림 고르기...", command=lambda s=slot: self.pick_image(s))
        im.add_separator()
        self.faces_var = tk.BooleanVar(value=bool(self.conf.get("faces_left")))
        im.add_checkbutton(label="넣은 그림이 왼쪽을 보고 있어요", variable=self.faces_var,
                           command=self.toggle_faces)
        im.add_command(label="기본 아리 그림으로 돌아가기", command=self.reset_images)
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
            M("응원해 줘", post(lambda: self.say("cheer"))),
            M("이름 바꾸기", post(self.rename)),
            M("이미지 바꾸기", pystray.Menu(
                *[M(f"{label} 그림 고르기...", post(lambda s=slot: self.pick_image(s)))
                  for slot, label in SLOTS],
                pystray.Menu.SEPARATOR,
                M("기본 아리 그림으로 돌아가기", post(self.reset_images)))),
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

        # 말랑한 몸 크기 (걸을 때 출렁, 착지 때 납작, 쉴 때 숨쉬기)
        wob = math.sin(self.phase * 2) * 0.05 if st == "walk" else 0
        breathe = math.sin(self.t * 0.08) * 0.025 if st == "sit" else 0
        sx = 1 + wob + self.squash * 0.7 - breathe
        sy = 1 - wob - self.squash + breathe
        if self.jump > 0:                  # 공중에선 살짝 길쭉
            sx, sy = sx * 0.95, sy * 1.06
        lift = abs(math.sin(self.phase)) * 3 if st == "walk" else 0
        rx, ry = 34 * sx, 30 * sy
        cy = -4 - ry - lift

        # 발 (몸 뒤에 먼저)
        for fx, off in ((-13, 0), (12, math.pi)):
            fl = max(0, math.sin(self.phase + off)) * 4 if st == "walk" else 0
            self.oval(fx - 8, -8 - fl, fx + 8, 0 - fl, fill=ORANGE_D, outline=LINE, width=lw)

        # 몸 (아래쪽이 살짝 평평한 덩어리)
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

        # 머리 위 새싹 (기분에 따라 살랑살랑)
        top = cy - ry + 1
        sway = math.sin(self.wag) * (4 if perk else 2)
        self.line([-2, top, -1 + sway * 0.4, top - 7], fill=LEAF_D, width=2.5 * S, smooth=True)
        lx, ly = -1 + sway * 0.4, top - 7
        self.poly([lx, ly, lx + 6 + sway, ly - 9, lx + 15 + sway, ly - 7, lx + 8, ly - 1],
                  fill=LEAF, outline=LEAF_D, width=lw * 0.8, smooth=True)

        # 눈 (마우스를 따라감)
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

        # 볼터치와 입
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
        # 하트·반짝이
        for px, py, ph, life, ch, col in self.parts:
            size = -int((12 + min(life, 20) * 0.3) * S)
            cv.create_text(self.cx + (px + math.sin(ph) * 5) * S, self.gy - py * S,
                           text=ch, fill=col, font=("Segoe UI Symbol", size))

        # 말풍선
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
