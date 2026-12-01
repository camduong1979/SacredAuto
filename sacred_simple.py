import ctypes
import ctypes.wintypes
import json
import os
import threading
import time
import keyboard
import pydirectinput
import pymem
import winsound

from AutoPotionClass import AutoPotion
from HotKeySetClass import HotKeySystem
from PotionPump import PotionPump
from VoiceAssistant import VoiceAssistant

pydirectinput.FAILSAFE = False
pydirectinput.PAUSE = 0  # Bỏ delay 0.1s mặc định sau mỗi lệnh của pydirectinput

_HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(_HERE, "sacred_config.json")
PROCESS_NAME = "Sacred_reborn.exe"


class SacredSimpleBot:
    """
    Phiên bản Auto gọn nhẹ chạy Console:
      1. Tự động bơm máu khi HP dưới ngưỡng cấu hình.
      2. Chạy các Hotkey/Macro thiết lập trong sacred_config.json.
      3. Hỗ trợ Farm Quest Macro độc lập (bật/tắt loại trừ lẫn nhau với Auto chính).
    """

    def __init__(self, config_path: str = CONFIG_PATH):
        self.config_path = config_path
        self.config = self.load_config()
        self.voice = VoiceAssistant()

        self.pm = None
        self.module_addr = None
        self.game_connected = False
        self.is_running = False
        self.quest_running = False

        self.exit_event = threading.Event()
        self._data_lock = threading.Lock()
        self._state_lock = threading.Lock()
        self._hp_percent = 100.0

        self.potion_sys = None
        self.potion_pump = PotionPump(self.config.get("potion_system", {}), self.voice)
        self.hotkey_sys = HotKeySystem(self.config.get("hotkey_system", {}))
        self._was_game_focused = False

    def load_config(self) -> dict:
        """Nạp cấu hình từ sacred_config.json."""
        try:
            with open(self.config_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            print(f"[CONFIG ERROR] Không thể đọc {self.config_path}: {e}")
            return {}

    def reload_config(self):
        """Nạp nóng cấu hình mới nhất sang các module đang dùng."""
        new_cfg = self.load_config()
        if not new_cfg:
            return
        self.config = new_cfg
        self.potion_pump.reload_config(self.config.get("potion_system", {}))
        self.hotkey_sys.reload_config(self.config.get("hotkey_system", {}))
        if self.is_running:
            self.hotkey_sys.set_suppress_enabled(
                True, active_checker=self._is_hotkey_context_active
            )

    def _close_pm(self):
        """Đóng process handle pymem an toàn để tránh rò rỉ handle khi reconnect/thoát."""
        if self.pm:
            try:
                self.pm.close_process()
            except Exception:
                pass
            self.pm = None
        self.module_addr = None
        self.potion_sys = None

    def connect_game(self) -> bool:
        """Kết nối process game và khởi tạo bộ đọc HP."""
        self._close_pm()
        try:
            self.pm = pymem.Pymem(PROCESS_NAME)
            module = pymem.process.module_from_name(self.pm.process_handle, PROCESS_NAME)
            self.module_addr = module.lpBaseOfDll
            self.potion_sys = AutoPotion(self.pm, self.module_addr)
            print(f"[CONNECT] Đã kết nối {PROCESS_NAME} (Base: {hex(self.module_addr)})")
            self.voice.speak("Hệ thống đã sẵn sàng. Chiến thôi đại ca!")
            return True
        except pymem.exception.ProcessNotFound:
            print(f"[CONNECT] Chưa thấy {PROCESS_NAME}. Đang chờ mở game...")
            return False
        except pymem.exception.CouldNotOpenProcess:
            print("[CONNECT ERROR] Không thể mở process game. Hãy chạy với quyền Administrator!")
            return False
        except Exception as e:
            print(f"[CONNECT ERROR] {e}")
            return False

    def _is_process_alive(self) -> bool:
        """Kiểm tra process game còn tồn tại trong RAM hay không."""
        if not self.pm or self.module_addr is None:
            return False
        try:
            self.pm.read_bytes(self.module_addr, 1)
            return True
        except Exception:
            return False

    def is_game_focused(self) -> bool:
        """Kiểm tra cửa sổ game có đang focus hay không (có thể tắt qua global.focus_guard)."""
        if not self.config.get("global", {}).get("focus_guard", True):
            return True
        if not self.pm or not getattr(self.pm, "process_id", None):
            return False
        try:
            hwnd = ctypes.windll.user32.GetForegroundWindow()
            if not hwnd:
                return False
            pid = ctypes.wintypes.DWORD()
            ctypes.windll.user32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
            return pid.value == self.pm.process_id
        except Exception:
            return False

    def _is_hotkey_context_active(self) -> bool:
        """Điều kiện cho phép hook chặn phím & thực thi hotkey."""
        return self.game_connected and self.is_running and self.is_game_focused()

    def set_bot_running(self, enabled: bool, announce: bool = True):
        """Bật/tắt Auto bơm máu & Hotkey (tự tắt Quest nếu bật Auto)."""
        with self._state_lock:
            if enabled:
                if self.quest_running:
                    self.quest_running = False
                    print("[QUEST] Đã tắt tự động để chuyển sang Auto.")
                self.reload_config()
                self.is_running = True
                # --- OLD CODE (REPLACED) ---
                # self._was_game_focused = self.is_game_focused()
                # self.hotkey_sys.set_suppress_enabled(
                #     True, active_checker=self._is_hotkey_context_active
                # )
                # print("[BOT] ĐÃ BẬT (Bơm máu + Hotkey).")
                # ---------------------------
                self._was_game_focused = self.is_game_focused()
                self.hotkey_sys.set_suppress_enabled(
                    True, active_checker=self._is_hotkey_context_active
                )
                print("[BOT] ĐÃ BẬT (Bơm máu + Hotkey).")
                if announce:
                    winsound.Beep(1000, 200)
                    self.voice.speak("Bot đã bật.")
            else:
                # --- OLD CODE (REPLACED) ---
                # self.is_running = False
                # self.hotkey_sys.release_all_inputs()
                # ---------------------------
                self.is_running = False
                self._was_game_focused = False
                self.hotkey_sys.set_suppress_enabled(False)
                self.hotkey_sys.release_all_inputs()
                self.hotkey_sys.clear_states()
                print("[BOT] ĐÃ TẠM DỪNG.")
                if announce:
                    winsound.Beep(500, 200)
                    self.voice.speak("Bot nghỉ ngơi.")

    def set_quest_running(self, enabled: bool, announce: bool = True):
        """Bật/tắt Farm Quest Macro (tự tắt Auto chính nếu bật Quest)."""
        with self._state_lock:
            if enabled:
                if self.is_running:
                    # --- OLD CODE (REPLACED) ---
                    # self.is_running = False
                    # self.hotkey_sys.release_all_inputs()
                    # ---------------------------
                    self.is_running = False
                    self._was_game_focused = False
                    self.hotkey_sys.set_suppress_enabled(False)
                    self.hotkey_sys.release_all_inputs()
                    self.hotkey_sys.clear_states()
                    print("[BOT] Đã tạm dừng tự động để chạy Farm Quest.")
                self.reload_config()
                self.quest_running = True
                quest_cfg = self.config.get("quest_system", {})
                trig_key = quest_cfg.get("trigger_key", "/")
                print(f"[QUEST] ĐÃ BẬT (Nhấn '{trig_key}' để chạy macro).")
                if announce:
                    winsound.Beep(800, 150)
                    self.voice.speak("Đã bật farm quest")
            else:
                self.quest_running = False
                print("[QUEST] ĐÃ TẮT.")
                if announce:
                    winsound.Beep(400, 150)
                    self.voice.speak("Đã tắt farm quest")

    def sensor_worker(self):
        """Luồng đọc % HP từ RAM (chu kỳ 50ms)."""
        while not self.exit_event.is_set():
            if self.game_connected and self.is_running and self.potion_sys:
                hp = self.potion_sys.get_hp_percent()
                if hp is None:
                    if not self._is_process_alive():
                        print("[SENSOR] Mất kết nối game. Sẽ thử kết nối lại...")
                        self.game_connected = False
                        self.is_running = False
                        self._was_game_focused = False
                        self.hotkey_sys.set_suppress_enabled(False)
                        self.hotkey_sys.release_all_inputs()
                        self.hotkey_sys.clear_states()
                        self._close_pm()
                    hp_val = 100.0
                elif not (0.0 <= hp <= 100.0):
                    # Lọc giá trị HP rác khi game đang tải map hoặc ngoài menu
                    hp_val = 100.0
                else:
                    hp_val = hp

                with self._data_lock:
                    self._hp_percent = hp_val

            time.sleep(0.05)

    def potion_worker(self):
        """Luồng kiểm tra HP và bơm máu độc lập (chu kỳ 20ms, không bị block bởi combo)."""
        while not self.exit_event.is_set():
            if not (self.game_connected and self.is_running):
                time.sleep(0.05)
                continue

            with self._data_lock:
                hp = self._hp_percent

            potion_cfg = self.config.get("potion_system", {})
            if potion_cfg.get("enabled", True):
                if self.potion_pump.tick(hp):
                    print(
                        f"[POTION] HP {hp:.1f}% < {self.potion_pump.threshold}% "
                        f"-> Bơm máu ('{self.potion_pump.key}')"
                    )

            time.sleep(0.02)

    def hotkey_worker(self):
        """Luồng lắng nghe và thực thi Hotkey tốc độ cao (chu kỳ 5ms)."""
        while not self.exit_event.is_set():
            if not (self.game_connected and self.is_running):
                time.sleep(0.05)
                continue

            if not self.is_game_focused():
                if self._was_game_focused:
                    self.hotkey_sys.release_all_inputs()
                    self.hotkey_sys.clear_states()
                self._was_game_focused = False
                time.sleep(0.05)
                continue

            self._was_game_focused = True

            self.hotkey_sys.run_check(
                on_trigger=lambda name: print(f"[HOTKEY] Kích hoạt: {name}")
            )

            time.sleep(0.005)

    def quest_worker(self):
        """Luồng lắng nghe phím toggle Quest và thực thi chuỗi Ctrl+X -> Click -> Enter."""
        toggle_was_down = False

        while not self.exit_event.is_set():
            try:
                quest_cfg = self.config.get("quest_system", {})
                if not quest_cfg.get("enabled", True):
                    time.sleep(0.1)
                    continue

                toggle_key = str(quest_cfg.get("toggle_key", ".")).strip().lower()
                if toggle_key:
                    toggle_is_down = keyboard.is_pressed(toggle_key)
                    if toggle_is_down and not toggle_was_down:
                        self.set_quest_running(not self.quest_running, announce=True)
                    toggle_was_down = toggle_is_down

                if self.quest_running and self.is_game_focused():
                    trig_key = str(quest_cfg.get("trigger_key", "/")).strip().lower() or "/"
                    if keyboard.is_pressed(trig_key):
                        d1 = float(quest_cfg.get("delay_step1", 0.1))
                        d2 = float(quest_cfg.get("delay_step2", 0.1))
                        d3 = float(quest_cfg.get("delay_step3", 0.4))

                        try:
                            pydirectinput.keyDown("ctrl")
                            pydirectinput.press("x")
                        finally:
                            pydirectinput.keyUp("ctrl")
                        time.sleep(d1)
                        pydirectinput.click(button="left")
                        time.sleep(d2)
                        pydirectinput.press("enter")
                        time.sleep(d3)
            except Exception as e:
                print(f"[QUEST ERROR] {e}")

            time.sleep(0.02)

    def _print_banner(self):
        toggle_key = self.config.get("global", {}).get("toggle_key", ",")
        pot = self.config.get("potion_system", {})
        quest = self.config.get("quest_system", {})
        print("==================================================")
        print("         SACRED AUTO - SIMPLE CONSOLE             ")
        print("==================================================")
        print(f"- Game target  : {PROCESS_NAME}")
        print(f"- Bật/Tắt Auto : Phím '{toggle_key}' (Mặc định đang NGHỈ)")
        print(
            f"- Bơm máu      : {'BẬT' if pot.get('enabled', True) else 'TẮT'} "
            f"(< {pot.get('threshold_percent', 30)}% -> '{pot.get('key', 'space')}')"
        )
        print(f"- Hotkeys      : {len(self.hotkey_sys.combos)} combo từ sacred_config.json")
        print(
            f"- Bảo vệ       : Focus Guard={'BẬT' if self.config.get('global', {}).get('focus_guard', True) else 'TẮT'} "
            f"| Chặn phím gốc={'BẬT' if self.config.get('hotkey_system', {}).get('use_selective_suppress', True) else 'TẮT'}"
        )
        print(
            f"- Farm Quest   : Toggle '{quest.get('toggle_key', '.')}' | "
            f"Chạy '{quest.get('trigger_key', '/')}'"
        )
        print("- Thoát        : Nhấn Ctrl+C tại cửa sổ Console")
        print("==================================================")

    def run(self):
        """Khởi chạy các luồng worker và vòng lặp điều khiển chính."""
        self._print_banner()

        try:
            ctypes.windll.winmm.timeBeginPeriod(1)
        except Exception:
            pass

        workers = [
            threading.Thread(target=self.sensor_worker, daemon=True, name="SensorWorker"),
            threading.Thread(target=self.potion_worker, daemon=True, name="PotionWorker"),
            threading.Thread(target=self.hotkey_worker, daemon=True, name="HotkeyWorker"),
            threading.Thread(target=self.quest_worker, daemon=True, name="QuestWorker"),
        ]
        for t in workers:
            t.start()

        toggle_was_down = False
        try:
            while not self.exit_event.is_set():
                if not self.game_connected:
                    self.is_running = False
                    self.game_connected = self.connect_game()
                    if not self.game_connected:
                        time.sleep(2.0)
                        continue

                toggle_key = str(
                    self.config.get("global", {}).get("toggle_key", ",")
                ).strip().lower()
                if toggle_key:
                    toggle_is_down = keyboard.is_pressed(toggle_key)
                    if toggle_is_down and not toggle_was_down:
                        self.set_bot_running(not self.is_running, announce=True)
                    toggle_was_down = toggle_is_down

                time.sleep(0.05)

        except KeyboardInterrupt:
            print("\n[EXIT] Đang dừng chương trình...")
        finally:
            self.exit_event.set()
            self.is_running = False
            self.quest_running = False
            self.hotkey_sys.set_suppress_enabled(False)
            self.hotkey_sys.uninstall_hook()
            self.hotkey_sys.release_all_inputs()
            self.hotkey_sys.clear_states()
            pydirectinput.keyUp("ctrl")
            self._close_pm()
            try:
                ctypes.windll.winmm.timeEndPeriod(1)
            except Exception:
                pass
            print("[EXIT] Đã dọn dẹp và thoát an toàn.")


if __name__ == "__main__":
    bot = SacredSimpleBot()
    bot.run()
