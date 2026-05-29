import tkinter as tk
from tkinter import ttk
import datetime
import winsound
import os

# 모듈 임포트
from alarm_manager import AlarmManager
from ui_components import (
    AlarmCard, AlarmEditDialog, 
    COLOR_BG, COLOR_CARD, COLOR_ACCENT, 
    COLOR_GREEN, COLOR_TEXT_MAIN, COLOR_TEXT_MUTED, 
    COLOR_BORDER, COLOR_DANGER
)

class AlarmRingWindow(tk.Toplevel):
    def __init__(self, parent, alarm, on_dismiss, on_snooze):
        super().__init__(parent)
        self.alarm = alarm
        self.on_dismiss = on_dismiss
        self.on_snooze = on_snooze
        
        self.title("🚨 알람 울림!")
        self.geometry("380x320")
        self.resizable(False, False)
        self.configure(bg=COLOR_DANGER)
        
        self.transient(parent)
        self.grab_set()
        self.attributes("-topmost", True)
        
        # 중앙 배치
        self.center_window(parent)
        
        # 경보음 비동기 재생 시작 (윈도우 기본 경고음 SystemHand 사용, 무한 루프)
        try:
            winsound.PlaySound("SystemHand", winsound.SND_ALIAS | winsound.SND_LOOP | winsound.SND_ASYNC)
        except Exception as e:
            print(f"경보음 재생 에러: {e}")
            
        self.flash_state = True
        self.flash_colors = [COLOR_DANGER, "#1A1A22"]
        
        self.create_widgets()
        self.flash()

    def center_window(self, parent):
        self.update_idletasks()
        px = parent.winfo_rootx()
        py = parent.winfo_rooty()
        pw = parent.winfo_width()
        ph = parent.winfo_height()
        
        w = self.winfo_width()
        h = self.winfo_height()
        
        x = px + (pw - w) // 2
        y = py + (ph - h) // 2
        self.geometry(f"+{x}+{y}")

    def create_widgets(self):
        # 경고 텍스트
        self.lbl_alert = tk.Label(
            self, 
            text="ALARM ACTIVE", 
            font=("Segoe UI", 12, "bold"), 
            fg=COLOR_TEXT_MAIN, 
            bg=COLOR_DANGER
        )
        self.lbl_alert.pack(pady=(35, 5))
        
        # 시간 표시
        self.lbl_time = tk.Label(
            self, 
            text=self.alarm.format_time(), 
            font=("Segoe UI", 36, "bold"), 
            fg=COLOR_TEXT_MAIN, 
            bg=COLOR_DANGER
        )
        self.lbl_time.pack(pady=5)
        
        # 라벨 표시
        label_text = self.alarm.label if self.alarm.label else "알람 시간입니다!"
        self.lbl_label = tk.Label(
            self, 
            text=label_text, 
            font=("Segoe UI Semibold", 14), 
            fg=COLOR_TEXT_MAIN, 
            bg=COLOR_DANGER,
            wraplength=320
        )
        self.lbl_label.pack(pady=(5, 30))
        
        # 버튼 영역
        btn_frame = tk.Frame(self, bg="")
        btn_frame.pack(fill="x", side="bottom", padx=30, pady=25)
        
        # 스누즈 버튼 (5분 뒤 다시 알림)
        self.btn_snooze = tk.Button(
            btn_frame,
            text="5분 후 다시 알림",
            font=("Segoe UI Semibold", 11),
            bg=COLOR_CARD,
            fg=COLOR_TEXT_MAIN,
            activebackground=COLOR_BORDER,
            activeforeground=COLOR_TEXT_MAIN,
            bd=0,
            cursor="hand2",
            command=self.snooze
        )
        self.btn_snooze.pack(side="left", expand=True, fill="x", padx=(0, 8), ipady=10)
        
        # 알람 해제 버튼
        self.btn_dismiss = tk.Button(
            btn_frame,
            text="알람 끄기",
            font=("Segoe UI Semibold", 11),
            bg=COLOR_TEXT_MAIN,
            fg=COLOR_DANGER,
            activebackground=COLOR_TEXT_MAIN,
            activeforeground=COLOR_DANGER,
            bd=0,
            cursor="hand2",
            command=self.dismiss
        )
        self.btn_dismiss.pack(side="right", expand=True, fill="x", padx=(8, 0), ipady=10)

    def flash(self):
        # 매 500ms마다 깜빡이는 애니메이션 시각 효과
        if not self.winfo_exists():
            return
        
        color = self.flash_colors[0] if self.flash_state else self.flash_colors[1]
        self.configure(bg=color)
        self.lbl_alert.configure(bg=color)
        self.lbl_time.configure(bg=color)
        self.lbl_label.configure(bg=color)
        self.flash_state = not self.flash_state
        
        self.flash_timer = self.after(500, self.flash)

    def stop_ring(self):
        try:
            winsound.PlaySound(None, 0)  # 사운드 정지
        except Exception as e:
            print(f"경보음 정지 에러: {e}")
            
    def dismiss(self):
        self.after_cancel(self.flash_timer)
        self.stop_ring()
        self.on_dismiss(self.alarm)
        self.destroy()

    def snooze(self):
        self.after_cancel(self.flash_timer)
        self.stop_ring()
        self.on_snooze(self.alarm)
        self.destroy()


class ModernAlarmApp:
    def __init__(self, root):
        self.root = root
        self.root.title("스마트 알람")
        self.root.geometry("420x650")
        self.root.configure(bg=COLOR_BG)
        
        # 프로그램 아이콘 혹은 타이틀 정렬
        self.root.resizable(False, False)
        
        self.manager = AlarmManager()
        self.ringing_window = None
        
        self.create_layout()
        self.refresh_alarm_list()
        
        # 실시간 시계 업데이트 및 알람 백그라운드 체크 스레드 구동
        self.update_clock()
        self.manager.start_checking(self.trigger_alarm, self.root)
        
        # 창이 닫힐 때 백그라운드 스레드 및 사운드 완전 종료
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def create_layout(self):
        # 1. 상단 시계 영역 (Header)
        self.header_frame = tk.Frame(self.root, bg=COLOR_BG)
        self.header_frame.pack(fill="x", padx=25, pady=(30, 20))
        
        # 실시간 시계
        self.lbl_time = tk.Label(
            self.header_frame, 
            text="00:00:00", 
            font=("Segoe UI Semibold", 38), 
            fg=COLOR_TEXT_MAIN, 
            bg=COLOR_BG
        )
        self.lbl_time.pack(anchor="w")
        
        # 오늘 날짜
        self.lbl_date = tk.Label(
            self.header_frame, 
            text="2026년 05월 29일 금요일", 
            font=("Segoe UI", 11), 
            fg=COLOR_ACCENT, 
            bg=COLOR_BG
        )
        self.lbl_date.pack(anchor="w", pady=(2, 0))
        
        # 구분선
        self.divider = tk.Frame(self.root, height=1, bg=COLOR_BORDER)
        self.divider.pack(fill="x", padx=25, pady=(0, 15))

        # 2. 알람 리스트 영역 (Scrollable Canvas)
        self.list_container = tk.Frame(self.root, bg=COLOR_BG)
        self.list_container.pack(fill="both", expand=True, padx=25)
        
        # 알람 목록 스크롤바와 캔버스 생성
        self.canvas = tk.Canvas(self.list_container, bg=COLOR_BG, highlightthickness=0)
        self.scrollbar = ttk.Scrollbar(self.list_container, orient="vertical", command=self.canvas.yview)
        
        self.scrollable_frame = tk.Frame(self.canvas, bg=COLOR_BG)
        self.scrollable_frame.bind(
            "<Configure>",
            lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        
        # 캔버스 윈도우 생성
        self.canvas_window = self.canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        
        # 캔버스 너비 동기화
        self.canvas.bind('<Configure>', lambda e: self.canvas.itemconfig(self.canvas_window, width=e.width))
        
        self.canvas.configure(yscrollcommand=self.scrollbar.set)
        
        self.canvas.pack(side="left", fill="both", expand=True)
        self.scrollbar.pack(side="right", fill="y")
        
        # 마우스 휠 바인딩
        self.canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        # 3. 하단 알람 추가 버튼 프레임
        self.footer_frame = tk.Frame(self.root, bg=COLOR_BG)
        self.footer_frame.pack(fill="x", side="bottom", padx=25, pady=25)
        
        self.btn_add = tk.Button(
            self.footer_frame,
            text="+ 알람 추가",
            font=("Segoe UI Semibold", 12),
            bg=COLOR_ACCENT,
            fg=COLOR_BG,
            activebackground=COLOR_ACCENT,
            activeforeground=COLOR_BG,
            bd=0,
            cursor="hand2",
            command=self.open_add_dialog
        )
        self.btn_add.pack(fill="x", ipady=12)

    def _on_mousewheel(self, event):
        # 캔버스 스크롤 동작
        self.canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")

    def update_clock(self):
        now = datetime.datetime.now()
        
        # 오전/오후 디지털 표기
        period = "오전" if now.hour < 12 else "오후"
        h12 = now.hour % 12
        if h12 == 0:
            h12 = 12
        time_str = f"{period} {h12:02d}:{now.minute:02d}:{now.second:02d}"
        
        # 날짜 한국어 표기
        day_names = ["월요일", "화요일", "수요일", "목요일", "금요일", "토요일", "일요일"]
        date_str = f"{now.year}년 {now.month:02d}월 {now.day:02d}일 {day_names[now.weekday()]}"
        
        self.lbl_time.config(text=time_str)
        self.lbl_date.config(text=date_str)
        
        # 1초마다 반복 업데이트
        self.root.after(1000, self.update_clock)

    def refresh_alarm_list(self):
        # 기존 카드 목록 위젯 모두 제거
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()
            
        alarms = sorted(self.manager.alarms, key=lambda a: (a.hour, a.minute))
        
        if not alarms:
            # 등록된 알람이 없을 때 빈화면 안내 문구
            lbl_empty = tk.Label(
                self.scrollable_frame,
                text="설정된 알람이 없습니다.\n새로운 알람을 추가해 보세요.",
                font=("Segoe UI", 11),
                fg=COLOR_TEXT_MUTED,
                bg=COLOR_BG,
                justify="center"
            )
            lbl_empty.pack(fill="both", expand=True, pady=100)
            return

        for alarm in alarms:
            card = AlarmCard(
                self.scrollable_frame,
                alarm=alarm,
                on_toggle=self.toggle_alarm,
                on_delete=self.delete_alarm,
                on_edit=self.open_edit_dialog
            )
            card.pack(fill="x", pady=(0, 10))

    # 알람 관리 비즈니스 로직 연동
    def toggle_alarm(self, alarm_id, is_active):
        self.manager.update_alarm_status(alarm_id, is_active)

    def delete_alarm(self, alarm_id):
        self.manager.remove_alarm(alarm_id)
        self.refresh_alarm_list()

    def open_add_dialog(self):
        AlarmEditDialog(self.root, alarm=None, on_save=self.save_alarm_callback)

    def open_edit_dialog(self, alarm):
        AlarmEditDialog(self.root, alarm=alarm, on_save=self.save_alarm_callback)

    def save_alarm_callback(self, alarm_id, hour, minute, days, label):
        if alarm_id:
            # 수정 처리: 기존 것을 제거하고 다시 등록
            self.manager.remove_alarm(alarm_id)
            
        self.manager.add_alarm(hour, minute, days, label)
        self.refresh_alarm_list()

    # 알람 백그라운드 체크 스레드가 알람 발생 감지 시 호출하는 콜백
    def trigger_alarm(self, alarm):
        # 이미 울리는 창이 켜져 있는 상태라면 스킵
        if self.ringing_window and self.ringing_window.winfo_exists():
            return
            
        # 알람 경보 창 실행
        self.ringing_window = AlarmRingWindow(
            self.root,
            alarm=alarm,
            on_dismiss=self.dismiss_alarm_callback,
            on_snooze=self.snooze_alarm_callback
        )

    def dismiss_alarm_callback(self, alarm):
        self.manager.dismiss_alarm(alarm)
        self.refresh_alarm_list()

    def snooze_alarm_callback(self, alarm):
        self.manager.snooze_alarm(alarm, minutes=5)
        self.refresh_alarm_list()

    def on_close(self):
        # 리소스 안전 종료
        try:
            winsound.PlaySound(None, 0)
        except:
            pass
        self.manager.stop_checking()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = ModernAlarmApp(root)
    root.mainloop()
