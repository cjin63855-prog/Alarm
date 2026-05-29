import tkinter as tk
from tkinter import ttk, messagebox
import datetime

# 디자인 테마 색상 정의
COLOR_BG = "#121216"           # 가장 어두운 배경색
COLOR_CARD = "#1E1E26"         # 카드 프레임 배경색
COLOR_ACCENT = "#00E5FF"       # 포인트 사이언 블루
COLOR_GREEN = "#00FF88"        # 활성화 토글/긍정 피드백 (네온 그린)
COLOR_TEXT_MAIN = "#FFFFFF"    # 메인 텍스트 (화이트)
COLOR_TEXT_MUTED = "#8A8A9E"   # 보조 텍스트 (그레이)
COLOR_BORDER = "#2D2D3D"       # 테두리 및 구분선
COLOR_DANGER = "#FF3366"       # 삭제/경고색 (네온 레드)

class ToggleSwitch(tk.Canvas):
    def __init__(self, parent, command=None, width=54, height=28, is_on=False):
        super().__init__(
            parent, 
            width=width, 
            height=height, 
            bg=COLOR_CARD, 
            highlightthickness=0, 
            cursor="hand2"
        )
        self.command = command
        self.width = width
        self.height = height
        self.is_on = is_on
        
        # 내부 마진 설정
        self.pad = 3
        self.r = (self.height - self.pad * 2) / 2  # 핸들 반지름
        
        self.draw_widget()
        self.bind("<Button-1>", self.toggle)

    def draw_widget(self):
        self.delete("all")
        
        # 둥근 트랙 배경 좌표
        x1, y1 = self.pad, self.pad
        x2, y2 = self.width - self.pad, self.height - self.pad
        radius = (y2 - y1) / 2
        
        fill_color = COLOR_GREEN if self.is_on else COLOR_BORDER
        
        # 둥근 사각형 그리기 (Tkinter에서 원과 사각형 조합으로 완벽한 둥근 캡슐 묘사)
        self.create_oval(x1, y1, x1 + radius*2, y2, fill=fill_color, outline="")
        self.create_oval(x2 - radius*2, y1, x2, y2, fill=fill_color, outline="")
        self.create_rectangle(x1 + radius, y1, x2 - radius, y2, fill=fill_color, outline="")
        
        # 핸들(원) 위치 결정
        if self.is_on:
            hx1 = self.width - self.pad - radius * 2 + 1
            hx2 = self.width - self.pad - 1
        else:
            hx1 = self.pad + 1
            hx2 = self.pad + radius * 2 - 1
            
        self.create_oval(hx1, hx1, hx2, hx2, fill=COLOR_TEXT_MAIN, outline="")

    def toggle(self, event=None):
        self.is_on = not self.is_on
        self.draw_widget()
        if self.command:
            self.command(self.is_on)

    def set_state(self, is_on):
        if self.is_on != is_on:
            self.is_on = is_on
            self.draw_widget()


class AlarmCard(tk.Frame):
    def __init__(self, parent, alarm, on_toggle, on_delete, on_edit):
        super().__init__(parent, bg=COLOR_CARD, bd=1, relief="flat", highlightbackground=COLOR_BORDER, highlightthickness=1)
        self.alarm = alarm
        self.on_toggle = on_toggle
        self.on_delete = on_delete
        self.on_edit = on_edit
        
        self.pack_propagate(False)
        self.config(height=90)
        
        # 카드 좌측: 알람 시간 정보
        self.left_frame = tk.Frame(self, bg=COLOR_CARD)
        self.left_frame.pack(side="left", fill="both", expand=True, padx=(15, 10), pady=10)
        
        # 알람 시간 텍스트
        self.lbl_time = tk.Label(
            self.left_frame, 
            text=self.alarm.format_time(), 
            font=("Segoe UI Semibold", 18), 
            fg=COLOR_TEXT_MAIN, 
            bg=COLOR_CARD
        )
        self.lbl_time.pack(anchor="w")
        
        # 요일 정보 + 라벨
        sub_text = self.alarm.format_days()
        if self.alarm.label:
            sub_text += f" • {self.alarm.label}"
            
        self.lbl_sub = tk.Label(
            self.left_frame, 
            text=sub_text, 
            font=("Segoe UI", 10), 
            fg=COLOR_TEXT_MUTED, 
            bg=COLOR_CARD
        )
        self.lbl_sub.pack(anchor="w", pady=(3, 0))

        # 카드 우측: 토글 스위치 및 삭제 버튼
        self.right_frame = tk.Frame(self, bg=COLOR_CARD)
        self.right_frame.pack(side="right", fill="y", padx=(10, 15), pady=10)
        
        # 토글 버튼 배치
        self.toggle = ToggleSwitch(
            self.right_frame, 
            command=self._handle_toggle, 
            is_on=self.alarm.active
        )
        self.toggle.pack(side="left", padx=(0, 10))
        
        # 편집 버튼
        self.btn_edit = tk.Button(
            self.right_frame,
            text="✎",
            font=("Segoe UI", 12),
            fg=COLOR_TEXT_MUTED,
            bg=COLOR_CARD,
            activeforeground=COLOR_ACCENT,
            activebackground=COLOR_CARD,
            bd=0,
            relief="flat",
            cursor="hand2",
            command=self._handle_edit
        )
        self.btn_edit.pack(side="left", padx=(0, 8))
        
        # 삭제 버튼 (X 표시)
        self.btn_delete = tk.Button(
            self.right_frame, 
            text="✕", 
            font=("Segoe UI", 12, "bold"), 
            fg=COLOR_TEXT_MUTED, 
            bg=COLOR_CARD, 
            activeforeground=COLOR_DANGER, 
            activebackground=COLOR_CARD,
            bd=0, 
            relief="flat",
            cursor="hand2",
            command=self._handle_delete
        )
        self.btn_delete.pack(side="left")
        
        # 마우스 오버 시 편집/삭제 버튼 색상 변화 효과
        self.btn_edit.bind("<Enter>", lambda e: self.btn_edit.config(fg=COLOR_ACCENT))
        self.btn_edit.bind("<Leave>", lambda e: self.btn_edit.config(fg=COLOR_TEXT_MUTED))
        self.btn_delete.bind("<Enter>", lambda e: self.btn_delete.config(fg=COLOR_DANGER))
        self.btn_delete.bind("<Leave>", lambda e: self.btn_delete.config(fg=COLOR_TEXT_MUTED))

    def _handle_toggle(self, is_active):
        # 글자 색상 흐리게 조정
        if is_active:
            self.lbl_time.config(fg=COLOR_TEXT_MAIN)
        else:
            self.lbl_time.config(fg=COLOR_TEXT_MUTED)
        self.on_toggle(self.alarm.id, is_active)

    def _handle_delete(self):
        self.on_delete(self.alarm.id)
        
    def _handle_edit(self):
        self.on_edit(self.alarm)


class AlarmEditDialog(tk.Toplevel):
    def __init__(self, parent, alarm=None, on_save=None):
        super().__init__(parent)
        self.alarm = alarm  # None이면 생성, 객체면 수정
        self.on_save = on_save
        
        self.title("알람 추가" if alarm is None else "알람 편집")
        self.geometry("380x450")
        self.resizable(False, False)
        self.configure(bg=COLOR_BG)
        self.transient(parent)  # 부모 윈도우 위로 강제 고정
        self.grab_set()         # 다이얼로그가 포커스를 독점
        
        # 윈도우 중앙 정렬
        self.center_window(parent)
        
        self.create_widgets()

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
        # 다크 테마 커스텀 스타일
        style = ttk.Style(self)
        style.theme_use("clam")
        style.configure("Custom.TCombobox", 
                        fieldbackground=COLOR_CARD, 
                        background=COLOR_BORDER, 
                        foreground=COLOR_TEXT_MAIN, 
                        arrowcolor=COLOR_ACCENT,
                        bordercolor=COLOR_BORDER)
        
        # 1. 시간 선택 프레임
        time_frame = tk.Frame(self, bg=COLOR_BG)
        time_frame.pack(fill="x", padx=30, pady=(25, 15))
        
        lbl_time_title = tk.Label(time_frame, text="시간 설정", font=("Segoe UI Semibold", 12), fg=COLOR_ACCENT, bg=COLOR_BG)
        lbl_time_title.pack(anchor="w", pady=(0, 10))
        
        # 시간 입력 위젯 (Combobox)
        selectors_frame = tk.Frame(time_frame, bg=COLOR_BG)
        selectors_frame.pack(anchor="w")
        
        # 오전/오후
        self.combo_ampm = ttk.Combobox(selectors_frame, values=["오전", "오후"], width=6, state="readonly", style="Custom.TCombobox")
        self.combo_ampm.pack(side="left", padx=(0, 10))
        
        # 시
        self.combo_hour = ttk.Combobox(selectors_frame, values=[f"{i:02d}" for i in range(1, 13)], width=5, state="readonly", style="Custom.TCombobox")
        self.combo_hour.pack(side="left", padx=(0, 5))
        
        lbl_colon = tk.Label(selectors_frame, text=":", font=("Segoe UI", 12, "bold"), fg=COLOR_TEXT_MAIN, bg=COLOR_BG)
        lbl_colon.pack(side="left", padx=5)
        
        # 분
        self.combo_minute = ttk.Combobox(selectors_frame, values=[f"{i:02d}" for i in range(60)], width=5, state="readonly", style="Custom.TCombobox")
        self.combo_minute.pack(side="left", padx=(5, 0))

        # 기본값 설정
        now = datetime.datetime.now()
        init_hour = now.hour
        init_minute = now.minute
        
        if self.alarm:
            init_hour = self.alarm.hour
            init_minute = self.alarm.minute
            
        ampm = "오전" if init_hour < 12 else "오후"
        h12 = init_hour % 12
        if h12 == 0:
            h12 = 12
            
        self.combo_ampm.set(ampm)
        self.combo_hour.set(f"{h12:02d}")
        self.combo_minute.set(f"{init_minute:02d}")

        # 2. 요일 반복 선택 프레임
        days_frame = tk.Frame(self, bg=COLOR_BG)
        days_frame.pack(fill="x", padx=30, pady=15)
        
        lbl_days_title = tk.Label(days_frame, text="반복 설정 (선택 안 할 시 일회성)", font=("Segoe UI Semibold", 12), fg=COLOR_ACCENT, bg=COLOR_BG)
        lbl_days_title.pack(anchor="w", pady=(0, 10))
        
        self.day_vars = []
        day_names = ["월", "화", "수", "목", "금", "토", "일"]
        
        # 7일 가로 배치용 컨테이너
        days_btn_frame = tk.Frame(days_frame, bg=COLOR_BG)
        days_btn_frame.pack(fill="x")
        
        # 기존 설정 정보 가져오기
        active_days = self.alarm.days if self.alarm else []
        
        for idx, name in enumerate(day_names):
            var = tk.BooleanVar(value=(idx in active_days))
            self.day_vars.append(var)
            
            # 커스텀 체크단추 대신 토글 스타일 효과를 주는 Button
            btn = tk.Button(
                days_btn_frame,
                text=name,
                font=("Segoe UI", 10),
                width=3,
                bd=1,
                relief="flat",
                cursor="hand2"
            )
            btn.pack(side="left", expand=True, padx=2)
            
            # 버튼 상태 동기화 함수
            def update_btn_style(b=btn, v=var):
                if v.get():
                    b.config(bg=COLOR_ACCENT, fg=COLOR_BG, activebackground=COLOR_ACCENT, activeforeground=COLOR_BG)
                else:
                    b.config(bg=COLOR_CARD, fg=COLOR_TEXT_MUTED, activebackground=COLOR_CARD, activeforeground=COLOR_TEXT_MUTED)
            
            # 클로저 변수 캡처
            def make_toggle_handler(v=var, btn_updater=update_btn_style):
                return lambda: [v.set(not v.get()), btn_updater()]
                
            btn.config(command=make_toggle_handler())
            update_btn_style()  # 초기 렌더링

        # 3. 알람 라벨(메모) 프레임
        label_frame = tk.Frame(self, bg=COLOR_BG)
        label_frame.pack(fill="x", padx=30, pady=15)
        
        lbl_memo_title = tk.Label(label_frame, text="라벨/메모", font=("Segoe UI Semibold", 12), fg=COLOR_ACCENT, bg=COLOR_BG)
        lbl_memo_title.pack(anchor="w", pady=(0, 8))
        
        self.entry_label = tk.Entry(
            label_frame, 
            font=("Segoe UI", 11), 
            bg=COLOR_CARD, 
            fg=COLOR_TEXT_MAIN, 
            bd=1, 
            relief="flat", 
            highlightbackground=COLOR_BORDER, 
            highlightcolor=COLOR_ACCENT, 
            highlightthickness=1,
            insertbackground=COLOR_TEXT_MAIN
        )
        self.entry_label.pack(fill="x", ipady=5)
        
        if self.alarm and self.alarm.label:
            self.entry_label.insert(0, self.alarm.label)

        # 4. 저장 및 취소 버튼
        action_frame = tk.Frame(self, bg=COLOR_BG)
        action_frame.pack(fill="x", side="bottom", padx=30, pady=25)
        
        btn_cancel = tk.Button(
            action_frame,
            text="취소",
            font=("Segoe UI Semibold", 11),
            bg=COLOR_CARD,
            fg=COLOR_TEXT_MAIN,
            activebackground=COLOR_BORDER,
            activeforeground=COLOR_TEXT_MAIN,
            bd=0,
            cursor="hand2",
            command=self.destroy
        )
        btn_cancel.pack(side="left", expand=True, fill="x", padx=(0, 8), ipady=8)
        
        btn_save = tk.Button(
            action_frame,
            text="저장",
            font=("Segoe UI Semibold", 11),
            bg=COLOR_GREEN,
            fg=COLOR_BG,
            activebackground=COLOR_GREEN,
            activeforeground=COLOR_BG,
            bd=0,
            cursor="hand2",
            command=self._save
        )
        btn_save.pack(side="right", expand=True, fill="x", padx=(8, 0), ipady=8)

    def _save(self):
        ampm = self.combo_ampm.get()
        h12 = int(self.combo_hour.get())
        minute = int(self.combo_minute.get())
        
        # 24시간 형식으로 변환
        hour = h12
        if ampm == "오후" and h12 != 12:
            hour += 12
        elif ampm == "오전" and h12 == 12:
            hour = 0
            
        # 선택된 요일 리스트 추출
        days = [idx for idx, var in enumerate(self.day_vars) if var.get()]
        label = self.entry_label.get().strip()
        
        if self.on_save:
            # 기존 알람이 있으면 ID를 전달하여 덮어씀
            alarm_id = self.alarm.id if self.alarm else None
            self.on_save(alarm_id, hour, minute, days, label)
            
        self.destroy()
