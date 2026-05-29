import json
import os
import time
import datetime
import threading
import uuid

class Alarm:
    def __init__(self, hour, minute, days=None, label="", active=True, id_str=None):
        self.id = id_str if id_str else str(uuid.uuid4())
        self.hour = int(hour)
        self.minute = int(minute)
        self.days = list(days) if days else []  # 0=월, 1=화, ..., 6=일. 비어 있으면 일회성
        self.label = label
        self.active = active
        
        # 런타임 상태 제어 변수 (JSON 저장 안 됨)
        self.snoozed_until = None
        self.last_triggered_date = None  # 중복 실행 방지용 (YYYY-MM-DD)

    def to_dict(self):
        return {
            "id": self.id,
            "hour": self.hour,
            "minute": self.minute,
            "days": self.days,
            "label": self.label,
            "active": self.active
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            hour=data["hour"],
            minute=data["minute"],
            days=data.get("days", []),
            label=data.get("label", ""),
            active=data.get("active", True),
            id_str=data.get("id")
        )

    def format_time(self):
        period = "오전" if self.hour < 12 else "오후"
        display_hour = self.hour % 12
        if display_hour == 0:
            display_hour = 12
        return f"{period} {display_hour:02d}:{self.minute:02d}"

    def format_days(self):
        if not self.days:
            return "일회성 알람"
        day_names = ["월", "화", "수", "목", "금", "토", "일"]
        if len(self.days) == 7:
            return "매일"
        # 평일/주말 매핑
        weekdays = [0, 1, 2, 3, 4]
        weekends = [5, 6]
        if sorted(self.days) == weekdays:
            return "평일 (월-금)"
        if sorted(self.days) == weekends:
            return "주말 (토-일)"
        
        sorted_days = sorted(self.days)
        return ", ".join(day_names[d] for d in sorted_days) + " 반복"


class AlarmManager:
    def __init__(self, filepath="alarms.json"):
        # workspace가 c:\Alarm 이므로 파일 저장 경로 설정
        self.filepath = os.path.join(os.path.dirname(os.path.abspath(__file__)), filepath)
        self.alarms = []
        self.lock = threading.Lock()
        self.running = False
        self.check_thread = None
        self.load_alarms()

    def load_alarms(self):
        with self.lock:
            if not os.path.exists(self.filepath):
                self.alarms = []
                return
            try:
                with open(self.filepath, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.alarms = [Alarm.from_dict(item) for item in data]
            except Exception as e:
                print(f"알람 로드 에러: {e}")
                self.alarms = []

    def save_alarms(self):
        with self.lock:
            try:
                data = [alarm.to_dict() for alarm in self.alarms]
                with open(self.filepath, "w", encoding="utf-8") as f:
                    json.dump(data, f, ensure_ascii=False, indent=4)
            except Exception as e:
                print(f"알람 저장 에러: {e}")

    def add_alarm(self, hour, minute, days=None, label=""):
        alarm = Alarm(hour, minute, days, label)
        with self.lock:
            self.alarms.append(alarm)
        self.save_alarms()
        return alarm

    def remove_alarm(self, alarm_id):
        with self.lock:
            self.alarms = [a for a in self.alarms if a.id != alarm_id]
        self.save_alarms()

    def update_alarm_status(self, alarm_id, active):
        with self.lock:
            for alarm in self.alarms:
                if alarm.id == alarm_id:
                    alarm.active = active
                    # 토글 활성화 시 상태 초기화
                    if active:
                        alarm.snoozed_until = None
                        alarm.last_triggered_date = None
                    break
        self.save_alarms()

    def snooze_alarm(self, alarm, minutes=5):
        with self.lock:
            # 현재 시간 기준으로 snooze 시간 설정
            now = datetime.datetime.now()
            alarm.snoozed_until = now + datetime.timedelta(minutes=minutes)
            alarm.last_triggered_date = None  # 다시 울리도록 초기화
            print(f"알람 스누즈 설정: {alarm.label} - {alarm.snoozed_until.strftime('%H:%M:%S')}까지")

    def dismiss_alarm(self, alarm):
        with self.lock:
            alarm.snoozed_until = None
            # 오늘 날짜를 트리거 기록에 등록하여 당일 다시 울림 방지
            alarm.last_triggered_date = datetime.date.today().isoformat()
            
            # 일회성 알람(days가 비어있는 경우)은 한 번 울리면 비활성화
            if not alarm.days:
                alarm.active = False
                
        self.save_alarms()

    def start_checking(self, callback_func, tk_root):
        """
        백그라운드에서 매초 알람을 검사하는 스레드를 시작합니다.
        tk_root를 사용해 Tkinter의 메인 스레드 안전성을 보장합니다.
        """
        if self.running:
            return
        self.running = True
        self.check_thread = threading.Thread(
            target=self._check_loop, 
            args=(callback_func, tk_root), 
            daemon=True
        )
        self.check_thread.start()

    def stop_checking(self):
        self.running = False

    def _check_loop(self, callback, root):
        while self.running:
            now = datetime.datetime.now()
            today_str = now.date().isoformat()
            current_weekday = now.weekday()  # 0=월, 1=화, ...
            
            triggered_alarms = []
            
            with self.lock:
                for alarm in self.alarms:
                    if not alarm.active:
                        continue
                    
                    # 1. 스누즈 알람 검사
                    if alarm.snoozed_until:
                        if now >= alarm.snoozed_until:
                            triggered_alarms.append(alarm)
                        continue
                        
                    # 2. 일반 알람 검사 (시, 분이 같은지)
                    if alarm.hour == now.hour and alarm.minute == now.minute:
                        # 오늘 날짜에 이미 실행됐는지 체크
                        if alarm.last_triggered_date == today_str:
                            continue
                            
                        # 반복 요일 체크
                        if alarm.days:
                            if current_weekday in alarm.days:
                                triggered_alarms.append(alarm)
                        else:
                            # 요일 설정이 없으면 일회성 알람으로 당일 시각에 트리거
                            triggered_alarms.append(alarm)

            # 알람 발생 시 Tkinter 메인 스레드에서 콜백 실행
            for alarm in triggered_alarms:
                # 즉시 last_triggered_date를 설정하여 중복 발생 방지
                with self.lock:
                    alarm.last_triggered_date = today_str
                    # 스누즈 해제
                    alarm.snoozed_until = None
                
                print(f"알람 트리거됨: {alarm.label} ({alarm.hour:02d}:{alarm.minute:02d})")
                root.after(0, callback, alarm)
                
            time.sleep(1)
