from collections import deque
import keyboard
import pydirectinput
import time

# ================= MODULE: HỆ THỐNG HOTKEY (MACRO) =================
class HotKeySystem:
    def __init__(self, config):
        # --- OLD CODE (REPLACED) ---
        # self.cfg = config
        # self.combos = config.get('combos', [])
        # self._key_states = {}   # Trạng thái phím trước đó để detect rising edge
        # print(f"[HOTKEY] Đã load {len(self.combos)} bộ combo.")
        # ---------------------------
        self.cfg = config or {}
        self.combos = self.cfg.get('combos', [])
        self._key_states = {}   # Trạng thái phím trước đó để detect rising edge
        self._suppressed_key_states = {}
        self._suppressed_map = {}  # (scan_code, is_keypad) -> list[combo]
        self._hook_events = deque()
        self._hook_handle = None
        self._suppress_enabled = False
        self._active_checker = None
        self._modifier_down = set()
        self._os_modifier_codes = self._resolve_os_modifier_codes()
        self._rebuild_suppressed_map()
        print(f"[HOTKEY] Đã load {len(self.combos)} bộ combo.")

    def reload_config(self, config):
        """[NEW 2026-09-01] Nạp nóng cấu hình mới từ sacred_config.json khi bật bot."""
        # --- OLD CODE (REPLACED) ---
        # self.cfg = config or {}
        # self.combos = self.cfg.get('combos', [])
        # self._key_states = {}
        # print(f"[HOTKEY] Đã nạp lại {len(self.combos)} bộ combo.")
        # ---------------------------
        self.cfg = config or {}
        self.combos = self.cfg.get('combos', [])
        self.clear_states()
        self._rebuild_suppressed_map()
        print(f"[HOTKEY] Đã nạp lại {len(self.combos)} bộ combo.")

    def clear_states(self):
        """Xóa trạng thái phím đang giữ và hàng đợi hook (dùng khi mất focus/tạm dừng)."""
        self._key_states.clear()
        self._suppressed_key_states.clear()
        self._hook_events.clear()

    @staticmethod
    def _resolve_os_modifier_codes():
        """Lấy tập scan code của Alt/Win để không bao giờ chặn nhầm phím tắt Windows."""
        codes = set()
        for mod in ('alt', 'left windows', 'right windows'):
            try:
                codes.update(keyboard.key_to_scan_codes(mod))
            except Exception:
                pass
        return codes

    def _rebuild_suppressed_map(self):
        """Lập bảng tra scan code cho các combo có suppress=true và enabled=true."""
        self._suppressed_map = {}
        for combo in self.combos:
            if not combo.get('enabled', True) or not combo.get('suppress', False):
                continue
            trigger_key = str(combo.get('trigger_key', '')).strip().lower()
            if not trigger_key or trigger_key in ['none', 'null', 'false', '']:
                continue
            try:
                scan_codes = keyboard.key_to_scan_codes(trigger_key)
                if not scan_codes:
                    continue
                is_keypad = trigger_key.startswith('num ')
                primary_sc = scan_codes[0]
                self._suppressed_map.setdefault((primary_sc, is_keypad), []).append(combo)
            except Exception as e:
                print(f"[HOTKEY WARNING] Không lấy được scan code cho '{trigger_key}': {e}")

    def set_suppress_enabled(self, enabled: bool, active_checker=None):
        """Bật/tắt chế độ chặn phím gốc có chọn lọc (kèm hàm kiểm tra focus game)."""
        self._suppress_enabled = bool(enabled)
        if active_checker is not None:
            self._active_checker = active_checker
        if self._suppress_enabled and self.cfg.get('use_selective_suppress', True):
            self.install_hook()
        else:
            self.uninstall_hook()

    def install_hook(self):
        """Cài đặt hook chặn phím có chọn lọc; tự fallback về chế độ thường nếu lỗi."""
        if self._hook_handle is not None:
            return True
        try:
            self._hook_handle = keyboard.hook(self._blocking_hook_callback, suppress=True)
            return True
        except Exception as e:
            print(f"[HOTKEY WARNING] Không thể cài hook suppress ({e}). Fallback chế độ thường.")
            self._hook_handle = None
            self._suppress_enabled = False
            return False

    def uninstall_hook(self):
        """Gỡ hook chặn phím an toàn."""
        if self._hook_handle is not None:
            try:
                self._hook_handle()
            except Exception:
                pass
            self._hook_handle = None
        self._modifier_down.clear()

    def _is_suppress_allowed(self) -> bool:
        """Chỉ cho phép chặn phím khi hook bật, config bật và game đang focus."""
        if not self._suppress_enabled:
            return False
        if not self.cfg.get('enabled', True):
            return False
        if not self.cfg.get('use_selective_suppress', True):
            return False
        if self._active_checker is not None and not self._active_checker():
            return False
        return True

    def _blocking_hook_callback(self, event):
        """Hook mức thấp: trả False để chặn phím gốc thuộc combo suppress, True để cho qua."""
        scan_code = getattr(event, 'scan_code', None)
        event_type = getattr(event, 'event_type', None)

        if scan_code in self._os_modifier_codes:
            if event_type == 'down':
                self._modifier_down.add(scan_code)
            elif event_type == 'up':
                self._modifier_down.discard(scan_code)
            return True

        if not self._is_suppress_allowed():
            return True

        # Không chặn khi đang giữ Alt hoặc Win (Alt+Tab, Win+D...)
        if self._modifier_down:
            return True

        is_keypad = bool(getattr(event, 'is_keypad', False))
        combos = self._suppressed_map.get((scan_code, is_keypad))
        if not combos:
            return True

        for combo in combos:
            trigger_key = str(combo.get('trigger_key', '')).strip().lower()
            if event_type == 'down':
                was_down = self._suppressed_key_states.get(trigger_key, False)
                self._suppressed_key_states[trigger_key] = True
                if not was_down:
                    self._hook_events.append(('down', combo))
            elif event_type == 'up':
                self._suppressed_key_states[trigger_key] = False
                self._hook_events.append(('up', combo))

        return False

    def release_all_inputs(self):
        """[NEW 2026-08-16] Xả toàn bộ phím và chuột để tạo Clean State,
        tránh xung đột khi người chơi đang đè giữ chuột/phím di chuyển hoặc đánh thường.
        """
        pydirectinput.mouseUp(button='left')
        pydirectinput.mouseUp(button='right')
        pydirectinput.keyUp('shift')

    def press_key(self, key):
        """[NEW 2026-09-01] Public API: Nhấn phím trực tiếp bằng direct input chuẩn"""
        pydirectinput.press(key)

    def _press_key(self, key):
        """Nhấn phím trực tiếp bằng direct input chuẩn"""
        self.press_key(key)

    def execute_step(self, step):
        """[NEW 2026-08-30] Thực thi 1 bước hành động đơn lẻ (dùng cho Step-by-Step Guarded Execution)."""
        action = step.get('action', 'press')
        key    = step.get('key', '')
        wait   = step.get('wait', 0.05)

        if action == 'press':
            self.press_key(key)
        elif action == 'click_right':
            hold = step.get('hold', 0)
            if hold > 0:
                pydirectinput.mouseDown(button='right')
                time.sleep(hold)
                pydirectinput.mouseUp(button='right')
            else:
                pydirectinput.rightClick()
        elif action == 'click_left':
            hold = step.get('hold', 0)
            if hold > 0:
                pydirectinput.mouseDown(button='left')
                time.sleep(hold)
                pydirectinput.mouseUp(button='left')
            else:
                pydirectinput.click()
        elif action in ['right_down', 'mouse_down_right']:
            pydirectinput.mouseDown(button='right')
        elif action in ['right_up', 'mouse_up_right']:
            pydirectinput.mouseUp(button='right')
        elif action in ['left_down', 'mouse_down_left']:
            pydirectinput.mouseDown(button='left')
        elif action in ['left_up', 'mouse_up_left']:
            pydirectinput.mouseUp(button='left')

        if wait > 0:
            time.sleep(wait)

    def _run_sequence(self, sequence):
        """[NEW 2026-08-30] Thực thi chuỗi hành động của combo trên một Clean State bằng execute_step."""
        # 1. Giải phóng sạch mọi nút đang bị giữ
        self.release_all_inputs()
        time.sleep(0.01)

        # 2. Thực thi từng bước hành động
        for step in sequence:
            self.execute_step(step)

    def execute_sequence(self, sequence):
        """[NEW 2026-08-11] Public API: Thực thi chuỗi hành động bất kỳ (cho Auto Buff System)"""
        self._run_sequence(sequence)

    def run_combo(self, combo_name):
        """Kích hoạt combo theo tên trực tiếp từ bot"""
        if not self.cfg.get('enabled', True):
            return False

        for combo in self.combos:
            if combo.get('name') == combo_name:
                self._run_sequence(combo['sequence'])
                return True
        return False

    def _is_combo_suppressed(self, combo) -> bool:
        """Kiểm tra combo này đang được xử lý qua hook suppress hay polling thường."""
        return (
            self._hook_handle is not None
            and self._suppress_enabled
            and self.cfg.get('use_selective_suppress', True)
            and bool(combo.get('suppress', False))
        )

    def _is_trigger_currently_down(self, combo) -> bool:
        """Kiểm tra phím kích hoạt của combo có đang được giữ hay không."""
        trigger_key = str(combo.get('trigger_key', '')).strip().lower()
        if not trigger_key:
            return False
        if self._is_combo_suppressed(combo):
            return bool(self._suppressed_key_states.get(trigger_key, False))
        return keyboard.is_pressed(trigger_key)

    def _resume_held_combos_if_needed(self):
        """Khôi phục các combo dạng giữ (vd: s/d) nếu phím vẫn đang được đè sau khi cast skill."""
        for combo in self.combos:
            if not combo.get('enabled', True):
                continue
            if not combo.get('on_release'):
                continue
            if not combo.get('resume_after_interrupt', True):
                continue
            if self._is_trigger_currently_down(combo):
                for step in combo.get('sequence', []):
                    self.execute_step(step)

    def _execute_combo_down(self, combo, on_trigger=None):
        """Thực thi chuỗi sequence của combo khi vừa nhấn xuống."""
        if on_trigger:
            on_trigger(combo['name'])
        self._run_sequence(combo.get('sequence', []))
        if not combo.get('on_release'):
            self._resume_held_combos_if_needed()

    def run_check(self, on_trigger=None):
        """[NEW 2026-09-01] Kiểm tra phím người dùng — rising edge & falling edge detection.
        on_trigger: callback tùy chọn để thông báo tên combo vừa kích hoạt cho HUD.
        """
        if not self.cfg.get('enabled', True):
            return

        # 1. Xử lý các sự kiện từ hook suppress (nếu đang bật)
        while self._hook_events:
            ev_type, combo = self._hook_events.popleft()
            if not combo.get('enabled', True):
                continue
            if ev_type == 'down':
                self._execute_combo_down(combo, on_trigger=on_trigger)
            elif ev_type == 'up':
                on_release = combo.get('on_release', [])
                if on_release:
                    for step in on_release:
                        self.execute_step(step)

        # 2. Xử lý các combo thường (hoặc fallback khi không dùng suppress)
        # --- OLD CODE (REPLACED) ---
        # for combo in self.combos:
        #     trigger_key = str(combo.get('trigger_key', '')).strip().lower()
        #
        #     if not trigger_key or trigger_key in ['none', 'null', 'false', '']:
        #         continue
        #
        #     is_down  = keyboard.is_pressed(trigger_key)
        #     was_down = self._key_states.get(trigger_key, False)
        #
        #     # 1. Rising edge: kích hoạt khi phím vừa được nhấn xuống
        #     if is_down and not was_down:
        #         if on_trigger:
        #             on_trigger(combo['name'])
        #         self._run_sequence(combo.get('sequence', []))
        #
        #     # 2. Falling edge: kích hoạt khi nhả phím (hỗ trợ hold combo Z/X)
        #     elif not is_down and was_down:
        #         on_release = combo.get('on_release', [])
        #         if on_release:
        #             for step in on_release:
        #                 self.execute_step(step)
        #
        #     self._key_states[trigger_key] = is_down
        # ---------------------------
        for combo in self.combos:
            if not combo.get('enabled', True):
                continue
            if self._is_combo_suppressed(combo):
                continue

            trigger_key = str(combo.get('trigger_key', '')).strip().lower()

            if not trigger_key or trigger_key in ['none', 'null', 'false', '']:
                continue

            is_down  = keyboard.is_pressed(trigger_key)
            was_down = self._key_states.get(trigger_key, False)

            # 1. Rising edge: kích hoạt khi phím vừa được nhấn xuống
            if is_down and not was_down:
                self._execute_combo_down(combo, on_trigger=on_trigger)

            # 2. Falling edge: kích hoạt khi nhả phím (hỗ trợ hold combo Z/X/S/D)
            elif not is_down and was_down:
                on_release = combo.get('on_release', [])
                if on_release:
                    for step in on_release:
                        self.execute_step(step)

            self._key_states[trigger_key] = is_down