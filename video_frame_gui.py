#!/usr/bin/env python3
import sys
import os
import subprocess
import random
import json
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton, QSpinBox, QComboBox,
    QProgressBar, QTextEdit, QFileDialog, QCheckBox, QGroupBox,
    QMessageBox, QGridLayout, QScrollArea, QFrame, QListWidget, QListWidgetItem,
    QDialog, QShortcut
)
from PyQt5.QtGui import QPixmap, QIcon, QFont, QKeySequence
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QSize, QUrl

try:
    import vlc
    VLC_AVAILABLE = True
except ImportError:
    VLC_AVAILABLE = False

try:
    from PyQt5.QtMultimedia import QMediaPlayer, QMediaContent
    from PyQt5.QtMultimediaWidgets import QVideoWidget
    QT_MULTIMEDIA_AVAILABLE = True
except ImportError:
    QT_MULTIMEDIA_AVAILABLE = False

class SettingsManager:
    def __init__(self):
        self.settings_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'settings.json')
        self.default_settings = {
            'output_dir': '',
            'default_frame_count': 10,
            'default_duration': 60,
            'keep_audio': True,
            'modify_md5': False,
            'auto_open_output': False,
            'preview_player': 'default',
            'vlc_path': '',
            'enable_logging': True,
            'theme': 'default'
        }
        self.settings = self.load_settings()
    
    def load_settings(self):
        if os.path.exists(self.settings_file):
            try:
                with open(self.settings_file, 'r', encoding='utf-8') as f:
                    saved = json.load(f)
                    settings = self.default_settings.copy()
                    settings.update(saved)
                    return settings
            except Exception as e:
                print(f"加载设置失败: {e}")
                return self.default_settings.copy()
        return self.default_settings.copy()
    
    def save_settings(self):
        try:
            with open(self.settings_file, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f, ensure_ascii=False, indent=4)
            return True
        except Exception as e:
            print(f"保存设置失败: {e}")
            return False
    
    def get(self, key):
        return self.settings.get(key, self.default_settings.get(key))
    
    def set(self, key, value):
        self.settings[key] = value
        self.save_settings()

class SettingsDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("系统设置")
        self.setGeometry(200, 200, 500, 550)
        self.settings_manager = parent.settings_manager if parent else SettingsManager()
        
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        output_group = QGroupBox("输出设置")
        output_layout = QVBoxLayout(output_group)
        
        self.output_dir_edit = QLineEdit()
        self.output_dir_edit.setText(self.settings_manager.get('output_dir'))
        output_dir_layout = QHBoxLayout()
        output_dir_layout.addWidget(self.output_dir_edit)
        output_dir_btn = QPushButton("浏览")
        output_dir_btn.clicked.connect(self.browse_output_dir)
        output_dir_layout.addWidget(output_dir_btn)
        output_layout.addLayout(output_dir_layout)
        
        self.auto_open_check = QCheckBox("处理完成后自动打开输出目录")
        self.auto_open_check.setChecked(self.settings_manager.get('auto_open_output'))
        output_layout.addWidget(self.auto_open_check)
        
        layout.addWidget(output_group)
        
        video_group = QGroupBox("视频设置")
        video_layout = QVBoxLayout(video_group)
        
        frame_count_layout = QHBoxLayout()
        frame_count_layout.addWidget(QLabel("默认抽帧数量:"))
        self.frame_count_spin = QSpinBox()
        self.frame_count_spin.setRange(1, 1000)
        self.frame_count_spin.setValue(self.settings_manager.get('default_frame_count'))
        frame_count_layout.addWidget(self.frame_count_spin)
        video_layout.addLayout(frame_count_layout)
        
        duration_layout = QHBoxLayout()
        duration_layout.addWidget(QLabel("默认视频截断时长 (秒):"))
        self.duration_spin = QSpinBox()
        self.duration_spin.setRange(1, 3600)
        self.duration_spin.setValue(self.settings_manager.get('default_duration'))
        duration_layout.addWidget(self.duration_spin)
        video_layout.addLayout(duration_layout)
        
        self.keep_audio_check = QCheckBox("保留原声音频")
        self.keep_audio_check.setChecked(self.settings_manager.get('keep_audio'))
        video_layout.addWidget(self.keep_audio_check)
        
        self.modify_md5_check = QCheckBox("生成后修改视频MD5（用于消重）")
        self.modify_md5_check.setChecked(self.settings_manager.get('modify_md5'))
        video_layout.addWidget(self.modify_md5_check)
        
        layout.addWidget(video_group)
        
        player_group = QGroupBox("预览播放器设置")
        player_layout = QVBoxLayout(player_group)
        
        player_layout.addWidget(QLabel("默认预览播放器:"))
        self.player_combo = QComboBox()
        self.player_combo.addItems(["系统默认播放器", "VLC播放器"])
        self.player_combo.setCurrentIndex(0 if self.settings_manager.get('preview_player') == 'default' else 1)
        player_layout.addWidget(self.player_combo)
        
        vlc_path_layout = QHBoxLayout()
        vlc_path_layout.addWidget(QLabel("VLC播放器路径:"))
        self.vlc_path_edit = QLineEdit()
        self.vlc_path_edit.setText(self.settings_manager.get('vlc_path'))
        vlc_path_layout.addWidget(self.vlc_path_edit)
        vlc_path_btn = QPushButton("浏览")
        vlc_path_btn.clicked.connect(self.browse_vlc_path)
        vlc_path_layout.addWidget(vlc_path_btn)
        player_layout.addLayout(vlc_path_layout)
        
        layout.addWidget(player_group)
        
        misc_group = QGroupBox("其他设置")
        misc_layout = QVBoxLayout(misc_group)
        
        self.logging_check = QCheckBox("启用日志记录")
        self.logging_check.setChecked(self.settings_manager.get('enable_logging'))
        misc_layout.addWidget(self.logging_check)
        
        layout.addWidget(misc_group)
        
        btn_layout = QHBoxLayout()
        self.ok_btn = QPushButton("确定")
        self.ok_btn.clicked.connect(self.save_settings)
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.reject)
        self.reset_btn = QPushButton("恢复默认")
        self.reset_btn.clicked.connect(self.reset_settings)
        btn_layout.addStretch()
        btn_layout.addWidget(self.reset_btn)
        btn_layout.addWidget(self.cancel_btn)
        btn_layout.addWidget(self.ok_btn)
        layout.addLayout(btn_layout)
    
    def browse_output_dir(self):
        dir_path = QFileDialog.getExistingDirectory(self, "选择输出目录")
        if dir_path:
            self.output_dir_edit.setText(dir_path)
    
    def browse_vlc_path(self):
        file_path = QFileDialog.getOpenFileName(self, "选择VLC播放器", "", "可执行文件 (*.exe)")
        if file_path[0]:
            self.vlc_path_edit.setText(file_path[0])
    
    def save_settings(self):
        self.settings_manager.set('output_dir', self.output_dir_edit.text())
        self.settings_manager.set('default_frame_count', self.frame_count_spin.value())
        self.settings_manager.set('default_duration', self.duration_spin.value())
        self.settings_manager.set('keep_audio', self.keep_audio_check.isChecked())
        self.settings_manager.set('modify_md5', self.modify_md5_check.isChecked())
        self.settings_manager.set('auto_open_output', self.auto_open_check.isChecked())
        self.settings_manager.set('preview_player', 'default' if self.player_combo.currentIndex() == 0 else 'vlc')
        self.settings_manager.set('vlc_path', self.vlc_path_edit.text())
        self.settings_manager.set('enable_logging', self.logging_check.isChecked())
        
        self.settings_manager.save_settings()
        QMessageBox.information(self, "提示", "设置已保存")
        self.accept()
    
    def reset_settings(self):
        if QMessageBox.question(self, "确认", "确定要恢复默认设置吗？") == QMessageBox.Yes:
            self.settings_manager.settings = self.settings_manager.default_settings.copy()
            self.settings_manager.save_settings()
            self.load_settings_to_ui()
    
    def load_settings_to_ui(self):
        self.output_dir_edit.setText(self.settings_manager.get('output_dir'))
        self.frame_count_spin.setValue(self.settings_manager.get('default_frame_count'))
        self.duration_spin.setValue(self.settings_manager.get('default_duration'))
        self.keep_audio_check.setChecked(self.settings_manager.get('keep_audio'))
        self.modify_md5_check.setChecked(self.settings_manager.get('modify_md5'))
        self.auto_open_check.setChecked(self.settings_manager.get('auto_open_output'))
        self.player_combo.setCurrentIndex(0 if self.settings_manager.get('preview_player') == 'default' else 1)
        self.vlc_path_edit.setText(self.settings_manager.get('vlc_path'))
        self.logging_check.setChecked(self.settings_manager.get('enable_logging'))

class FramePreviewDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("帧预览")
        self.setGeometry(200, 200, 900, 600)
        
        self.preview_layout = QVBoxLayout(self)
        
        self.title_label = QLabel("随机抽取的帧预览")
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        self.title_label.setFont(title_font)
        self.title_label.setAlignment(Qt.AlignCenter)
        self.preview_layout.addWidget(self.title_label)
        
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_content = QWidget()
        self.grid_layout = QGridLayout(self.scroll_content)
        self.scroll_area.setWidget(self.scroll_content)
        self.preview_layout.addWidget(self.scroll_area)
        
        self.button_layout = QHBoxLayout()
        self.regenerate_btn = QPushButton("重新生成")
        self.regenerate_btn.clicked.connect(self.regenerate_frames)
        self.button_layout.addWidget(self.regenerate_btn)
        
        self.export_btn = QPushButton("导出帧")
        self.export_btn.setStyleSheet("background-color: #FF9800; color: white; font-weight: bold;")
        self.export_btn.clicked.connect(self.export_frames)
        self.button_layout.addWidget(self.export_btn)
        
        self.close_btn = QPushButton("关闭")
        self.close_btn.clicked.connect(self.close)
        self.button_layout.addWidget(self.close_btn)
        
        self.preview_layout.addLayout(self.button_layout)
        
        self.parent = parent
        self.frame_labels = []
        self.timestamps = []
        self.current_video = ""
        self.num_frames = 5
        self.frame_paths = []
        
    def set_frames(self, video_path, timestamps, frame_paths):
        self.current_video = video_path
        self.timestamps = timestamps
        self.num_frames = len(timestamps)
        self.frame_paths = frame_paths
        
        for label in self.frame_labels:
            label.deleteLater()
        self.frame_labels.clear()
        
        cols = 3
        for i, (ts, frame_path) in enumerate(zip(timestamps, frame_paths)):
            row = i // cols
            col = i % cols
            
            frame_widget = QWidget()
            frame_layout = QVBoxLayout(frame_widget)
            
            pixmap = QPixmap(frame_path)
            if not pixmap.isNull():
                pixmap = pixmap.scaled(200, 150, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            
            label = QLabel()
            label.setPixmap(pixmap)
            label.setAlignment(Qt.AlignCenter)
            frame_layout.addWidget(label)
            
            time_label = QLabel(f"帧 {i+1}: {ts:.2f}秒")
            time_label.setAlignment(Qt.AlignCenter)
            time_label.setStyleSheet("font-size: 12px; color: #666;")
            frame_layout.addWidget(time_label)
            
            self.grid_layout.addWidget(frame_widget, row, col)
            self.frame_labels.append(label)
        
        self.show()
    
    def regenerate_frames(self):
        if self.parent and self.current_video:
            self.parent.regenerate_preview_frames(self.current_video, self.num_frames, self)
    
    def export_frames(self):
        if not self.frame_paths:
            QMessageBox.warning(self, "警告", "没有可导出的帧")
            return
        
        output_dir = QFileDialog.getExistingDirectory(self, "选择导出目录")
        if not output_dir:
            return
        
        import shutil
        success_count = 0
        fail_count = 0
        
        video_name = os.path.splitext(os.path.basename(self.current_video))[0]
        
        for i, (ts, frame_path) in enumerate(zip(self.timestamps, self.frame_paths)):
            try:
                output_filename = f"{video_name}_frame_{i+1}_{ts:.2f}s.jpg"
                output_path = os.path.join(output_dir, output_filename)
                shutil.copy2(frame_path, output_path)
                success_count += 1
            except Exception as e:
                fail_count += 1
                self.parent.add_log(f"导出帧 {i+1} 失败: {str(e)}")
        
        if success_count == len(self.frame_paths):
            QMessageBox.information(self, "成功", f"所有 {success_count} 帧已成功导出到:\n{output_dir}")
        elif success_count > 0:
            QMessageBox.warning(self, "部分成功", f"成功导出 {success_count} 帧，失败 {fail_count} 帧\n导出目录: {output_dir}")
        else:
            QMessageBox.critical(self, "失败", "未能导出任何帧")

class VideoPlayerDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("视频预览")
        self.setGeometry(100, 100, 800, 600)
        
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)
        self.layout.setSpacing(0)
        
        if QT_MULTIMEDIA_AVAILABLE:
            self.video_widget = QVideoWidget()
            self.video_widget.setStyleSheet("background-color: black;")
            self.video_widget.setMinimumSize(QSize(800, 450))
            self.layout.addWidget(self.video_widget)
            
            self.media_player = QMediaPlayer(self)
            self.media_player.setVideoOutput(self.video_widget)
        else:
            self.video_frame = QFrame()
            self.video_frame.setStyleSheet("background-color: black;")
            self.video_frame.setMinimumSize(QSize(800, 450))
            self.layout.addWidget(self.video_frame)
            
            self.instance = None
            self.player = None
            self.media = None
        
        self.control_bar = QWidget()
        self.control_bar.setStyleSheet("background-color: #2b2b2b;")
        self.control_layout = QHBoxLayout(self.control_bar)
        self.control_layout.setContentsMargins(10, 5, 10, 5)
        self.control_layout.setSpacing(10)
        
        self.play_btn = QPushButton("播放")
        self.play_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                border: none;
                padding: 6px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #388E3C;
            }
        """)
        self.play_btn.clicked.connect(self.toggle_play)
        self.control_layout.addWidget(self.play_btn)
        
        self.stop_btn = QPushButton("停止")
        self.stop_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                border: none;
                padding: 6px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #D32F2F;
            }
        """)
        self.stop_btn.clicked.connect(self.stop)
        self.control_layout.addWidget(self.stop_btn)
        
        self.control_layout.addStretch()
        
        self.time_label = QLabel("00:00 / 00:00")
        self.time_label.setStyleSheet("color: white; font-size: 13px;")
        self.control_layout.addWidget(self.time_label)
        
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setStyleSheet("""
            QSlider::groove:horizontal {
                height: 6px;
                background: #555;
                border-radius: 3px;
            }
            QSlider::handle:horizontal {
                background: #1a73e8;
                width: 16px;
                margin: -4px 0;
                border-radius: 8px;
            }
        """)
        self.slider.sliderMoved.connect(self.set_position)
        self.control_layout.addWidget(self.slider)
        
        self.layout.addWidget(self.control_bar)
        
        self.is_playing = False
        
        self.shortcut_play = QShortcut(QKeySequence('Space'), self)
        self.shortcut_play.activated.connect(self.toggle_play)
        
        self.shortcut_escape = QShortcut(QKeySequence('Esc'), self)
        self.shortcut_escape.activated.connect(self.close)

    def play_video(self, video_path):
        if QT_MULTIMEDIA_AVAILABLE:
            media_content = QMediaContent(QUrl.fromLocalFile(video_path))
            self.media_player.setMedia(media_content)
            self.media_player.play()
            self.is_playing = True
            self.play_btn.setText("暂停")
        elif VLC_AVAILABLE:
            if self.player:
                self.player.stop()
                self.player.release()
            
            if not self.instance:
                self.instance = vlc.Instance()
            
            self.player = self.instance.media_player_new()
            self.media = self.instance.media_new(video_path)
            self.player.set_media(self.media)
            self.player.set_hwnd(self.video_frame.winId())
            self.player.play()
            self.is_playing = True
            self.play_btn.setText("暂停")
        else:
            QMessageBox.warning(self, "警告", "未安装视频播放库，请安装 python-vlc 或确保 Qt Multimedia 可用")
    
    def toggle_play(self):
        if QT_MULTIMEDIA_AVAILABLE:
            if self.is_playing:
                self.media_player.pause()
                self.play_btn.setText("播放")
            else:
                self.media_player.play()
                self.play_btn.setText("暂停")
            self.is_playing = not self.is_playing
        elif VLC_AVAILABLE and self.player:
            if self.is_playing:
                self.player.pause()
                self.play_btn.setText("播放")
            else:
                self.player.play()
                self.play_btn.setText("暂停")
            self.is_playing = not self.is_playing
    
    def stop(self):
        self.is_playing = False
        self.play_btn.setText("播放")
        self.time_label.setText("00:00 / 00:00")
        self.slider.setValue(0)
        
        if QT_MULTIMEDIA_AVAILABLE:
            self.media_player.stop()
        elif VLC_AVAILABLE and self.player:
            self.player.stop()
    
    def set_position(self, value):
        if QT_MULTIMEDIA_AVAILABLE and self.media_player.duration() > 0:
            self.media_player.setPosition(value * self.media_player.duration() / 1000)
        elif VLC_AVAILABLE and self.player:
            self.player.set_position(value / 1000.0)
            self.slider.setRange(0, 1000)
    
    def timerEvent(self, event):
        if self.player and self.is_playing:
            current_time = self.player.get_time() // 1000
            duration = self.player.get_length() // 1000
            
            if duration > 0:
                position = int((current_time / duration) * 1000)
                self.slider.setValue(position)
                
                current_str = self.format_time(current_time)
                duration_str = self.format_time(duration)
                self.time_label.setText(f"{current_str} / {duration_str}")
    
    def format_time(self, seconds):
        mins = seconds // 60
        secs = seconds % 60
        return f"{mins:02d}:{secs:02d}"
    
    def closeEvent(self, event):
        if self.player:
            self.player.stop()
            self.player.release()
        if self.instance:
            self.instance.release()
        event.accept()

class VideoInfoWorker(QThread):
    video_info_ready = pyqtSignal(str, float, int, float)
    error_occurred = pyqtSignal(str)
    
    def __init__(self, video_path):
        super().__init__()
        self.video_path = video_path
    
    def run(self):
        try:
            cmd = [
                'ffprobe',
                '-v', 'quiet',
                '-print_format', 'json',
                '-show_streams',
                self.video_path
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, check=True, encoding='utf-8', errors='replace')
            info = json.loads(result.stdout)
            
            duration = 0
            total_frames = 0
            fps = 30.0
            
            for stream in info.get('streams', []):
                if stream.get('codec_type') == 'video':
                    duration = float(stream.get('duration', 0))
                    if duration == 0:
                        duration = float(stream.get('duration_ts', 0)) / float(stream.get('time_base', '1/1').split('/')[1])
                    
                    r_frame_rate = stream.get('r_frame_rate', '30/1')
                    if '/' in r_frame_rate:
                        num, denom = r_frame_rate.split('/')
                        fps = float(num) / float(denom)
                        total_frames = int(duration * fps)
                    else:
                        fps = float(r_frame_rate)
                        total_frames = int(fps * duration)
            
            self.video_info_ready.emit(self.video_path, duration, total_frames, fps)
        except Exception as e:
            self.error_occurred.emit(f"获取视频信息失败: {str(e)}")

class LogDialog(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()
    
    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(15, 15, 15, 15)
        layout.setSpacing(10)
        
        title = QLabel("处理日志")
        title.setStyleSheet("font-size: 16px; font-weight: bold; color: #1a73e8;")
        layout.addWidget(title)
        
        self.log_text = QTextEdit()
        self.log_text.setReadOnly(True)
        self.log_text.setStyleSheet("""
            QTextEdit {
                background-color: #f8f9fa; 
                font-family: 'Consolas', 'Monaco', monospace;
                font-size: 13px;
                border: 1px solid #dee2e6;
                border-radius: 4px;
                padding: 10px;
                color: #333;
            }
        """)
        layout.addWidget(self.log_text)
        
        btn_layout = QHBoxLayout()
        btn_layout.addStretch()
        
        clear_btn = QPushButton("清空日志")
        clear_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336; 
                color: white; 
                font-weight: bold; 
                padding: 8px 18px;
                border: none;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #D32F2F;
            }
        """)
        clear_btn.clicked.connect(self.clear_log)
        btn_layout.addWidget(clear_btn)
        
        close_btn = QPushButton("关闭")
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #607D8B; 
                color: white; 
                font-weight: bold; 
                padding: 8px 18px;
                border: none;
                border-radius: 4px;
            }
            QPushButton:hover {
                background-color: #455A64;
            }
        """)
        close_btn.clicked.connect(self.close)
        btn_layout.addWidget(close_btn)
        
        layout.addLayout(btn_layout)
    
    def clear_log(self):
        self.log_text.clear()
        main_window = self.parent()
        if main_window and hasattr(main_window, 'log_messages'):
            main_window.log_messages.clear()
            main_window.last_log_message = ""

class WorkerThread(QThread):
    progress_updated = pyqtSignal(int, str)
    video_info_ready = pyqtSignal(float, int, float)
    output_video_info = pyqtSignal(float, int, float, str)
    task_completed = pyqtSignal(bool, str, str)
    error_occurred = pyqtSignal(str)
    batch_progress = pyqtSignal(int, int, str)

    def __init__(self, input_videos, num_frames, output_dir, is_batch=False, use_trim=False, trim_start=0, trim_end=60, trim_mode='copy', modify_md5=False, use_extract=True, generate_thumbnail=False, keep_audio=True):
        super().__init__()
        self.input_videos = input_videos if isinstance(input_videos, list) else [input_videos]
        self.num_frames = num_frames
        self.output_dir = output_dir
        self.is_batch = is_batch
        self.is_running = True
        self.use_trim = use_trim
        self.trim_start = trim_start
        self.trim_end = trim_end
        self.trim_mode = trim_mode
        self.modify_md5 = modify_md5
        self.use_extract = use_extract
        self.generate_thumbnail = generate_thumbnail
        self.keep_audio = keep_audio

    def trim_video(self, input_video, output_video):
        try:
            import tempfile
            import shutil
            
            temp_dir = tempfile.mkdtemp(prefix="VideoFrameExtractor_trim_")
            trimmed_video = os.path.join(temp_dir, "trimmed.mp4")
            
            duration = self.trim_end - self.trim_start
            
            is_mov = input_video.lower().endswith('.mov')
            
            if self.trim_mode == 'copy':
                cmd = [
                    'ffmpeg',
                    '-i', input_video,
                    '-ss', str(self.trim_start),
                    '-t', str(duration),
                    '-c:v', 'copy',
                    '-avoid_negative_ts', 'make_zero',
                    '-movflags', '+faststart',
                    '-y',
                    trimmed_video
                ]
                
                if is_mov:
                    cmd.insert(cmd.index('-movflags'), '-ignore_unknown')
                
                if self.keep_audio:
                    insert_pos = cmd.index('-movflags')
                    cmd[insert_pos:insert_pos] = ['-c:a', 'copy']
                else:
                    insert_pos = cmd.index('-movflags')
                    cmd[insert_pos:insert_pos] = ['-an']
            else:
                cmd = [
                    'ffmpeg',
                    '-i', input_video,
                    '-ss', str(self.trim_start),
                    '-t', str(duration),
                    '-c:v', 'libx264',
                    '-crf', '18',
                    '-preset', 'medium',
                    '-movflags', '+faststart',
                    '-y',
                    trimmed_video
                ]
                
                if self.keep_audio:
                    insert_pos = cmd.index('-movflags')
                    cmd[insert_pos:insert_pos] = ['-c:a', 'aac']
                else:
                    insert_pos = cmd.index('-movflags')
                    cmd[insert_pos:insert_pos] = ['-an']
            
            success, result = self.run_ffmpeg_command(cmd)
            
            if not success and self.trim_mode == 'copy':
                self.error_occurred.emit(f"快速模式失败，尝试精确模式处理...")
                shutil.rmtree(temp_dir)
                temp_dir = tempfile.mkdtemp(prefix="VideoFrameExtractor_trim_")
                trimmed_video = os.path.join(temp_dir, "trimmed.mp4")
                
                cmd = [
                    'ffmpeg',
                    '-i', input_video,
                    '-ss', str(self.trim_start),
                    '-t', str(duration),
                    '-c:v', 'libx264',
                    '-crf', '18',
                    '-preset', 'medium',
                    '-movflags', '+faststart',
                    '-y',
                    trimmed_video
                ]
                
                if self.keep_audio:
                    insert_pos = cmd.index('-movflags')
                    cmd[insert_pos:insert_pos] = ['-c:a', 'aac']
                else:
                    insert_pos = cmd.index('-movflags')
                    cmd[insert_pos:insert_pos] = ['-an']
                
                success, result = self.run_ffmpeg_command(cmd)
                if not success:
                    shutil.rmtree(temp_dir)
                    return None, f"截断视频失败: {result}"
            
            elif not success:
                shutil.rmtree(temp_dir)
                return None, f"截断视频失败: {result}"
            
            return trimmed_video, None
        except Exception as e:
            return None, f"截断视频错误: {str(e)}"

    def direct_trim_video(self, input_video, output_video, duration, fps):
        try:
            trim_duration = self.trim_end - self.trim_start
            
            is_mov = input_video.lower().endswith('.mov')
            
            if self.trim_mode == 'copy':
                cmd = [
                    'ffmpeg',
                    '-i', input_video,
                    '-ss', str(self.trim_start),
                    '-t', str(trim_duration),
                    '-c:v', 'copy',
                    '-avoid_negative_ts', 'make_zero',
                    '-movflags', '+faststart',
                    '-y',
                    output_video
                ]
                
                if is_mov:
                    cmd.insert(cmd.index('-movflags'), '-ignore_unknown')
                
                if self.keep_audio:
                    insert_pos = cmd.index('-movflags')
                    cmd[insert_pos:insert_pos] = ['-c:a', 'copy']
                else:
                    insert_pos = cmd.index('-movflags')
                    cmd[insert_pos:insert_pos] = ['-an']
            else:
                cmd = [
                    'ffmpeg',
                    '-i', input_video,
                    '-ss', str(self.trim_start),
                    '-t', str(trim_duration),
                    '-c:v', 'libx264',
                    '-crf', '18',
                    '-preset', 'medium',
                    '-movflags', '+faststart',
                    '-y',
                    output_video
                ]
                
                if self.keep_audio:
                    insert_pos = cmd.index('-movflags')
                    cmd[insert_pos:insert_pos] = ['-c:a', 'aac']
                else:
                    insert_pos = cmd.index('-movflags')
                    cmd[insert_pos:insert_pos] = ['-an']
            
            success, result = self.run_ffmpeg_command(cmd)
            
            if not success and self.trim_mode == 'copy':
                self.error_occurred.emit(f"快速模式失败，尝试精确模式处理...")
                
                cmd = [
                    'ffmpeg',
                    '-i', input_video,
                    '-ss', str(self.trim_start),
                    '-t', str(trim_duration),
                    '-c:v', 'libx264',
                    '-crf', '18',
                    '-preset', 'medium',
                    '-movflags', '+faststart',
                    '-y',
                    output_video
                ]
                
                if self.keep_audio:
                    insert_pos = cmd.index('-movflags')
                    cmd[insert_pos:insert_pos] = ['-c:a', 'aac']
                else:
                    insert_pos = cmd.index('-movflags')
                    cmd[insert_pos:insert_pos] = ['-an']
                
                success, result = self.run_ffmpeg_command(cmd)
                if not success:
                    return False, f"截断视频失败: {result}"
            
            elif not success:
                return False, f"截断视频失败: {result}"
            
            return True, None
        except Exception as e:
            return False, f"截断视频错误: {str(e)}"

    def _modify_md5(self, file_path):
        try:
            import random
            with open(file_path, "ab") as f:
                random_bytes = bytes([random.randint(0, 255) for _ in range(16)])
                f.write(random_bytes)
            return True, None
        except Exception as e:
            return False, f"修改MD5失败: {str(e)}"

    def _generate_thumbnail(self, video_path, output_path, time="00:00:05"):
        try:
            cmd = [
                'ffmpeg',
                '-ss', time,
                '-i', video_path,
                '-vframes', '1',
                '-f', 'image2',
                '-y',
                output_path
            ]
            success, result = self.run_ffmpeg_command(cmd)
            if not success:
                return False, result
            return True, None
        except Exception as e:
            return False, f"生成缩略图错误: {str(e)}"
    
    def _calculate_md5(self, file_path):
        try:
            import hashlib
            md5_hash = hashlib.md5()
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    md5_hash.update(chunk)
            return md5_hash.hexdigest()
        except Exception as e:
            return f"计算失败: {str(e)}"

    def get_video_info(self, input_video):
        try:
            cmd = [
                'ffprobe',
                '-v', 'quiet',
                '-print_format', 'json',
                '-show_streams',
                input_video
            ]
            success, result = self.run_ffmpeg_command(cmd)
            if not success:
                raise Exception(result)
            info = json.loads(result)
            
            duration = 0
            total_frames = 0
            fps = 30.0
            
            for stream in info.get('streams', []):
                if stream.get('codec_type') == 'video':
                    duration = float(stream.get('duration', 0))
                    if duration == 0:
                        duration = float(stream.get('duration_ts', 0)) / float(stream.get('time_base', '1/1').split('/')[1])
                    
                    r_frame_rate = stream.get('r_frame_rate', '30/1')
                    try:
                        if '/' in r_frame_rate:
                            num, denom = r_frame_rate.split('/')
                            fps = float(num) / float(denom)
                        else:
                            fps = float(r_frame_rate)
                    except (ValueError, ZeroDivisionError):
                        fps = 30.0
                    
                    if fps <= 0 or not isinstance(fps, (int, float)):
                        fps = 30.0
                    
                    total_frames = int(duration * fps) if duration > 0 else 0
            
            return duration, total_frames, fps
        except Exception as e:
            self.error_occurred.emit(f"获取视频信息失败: {str(e)}")
            return 0, 0, 30.0

    def generate_random_timestamps(self, duration):
        if self.num_frames <= 0:
            return []
        
        timestamps = []
        for _ in range(self.num_frames):
            timestamp = random.uniform(0, duration)
            timestamps.append(timestamp)
        timestamps.sort()
        return timestamps

    def run_ffmpeg_command(self, cmd):
        import threading
        import time
        
        try:
            cmd_str = ' '.join(f'"{arg}"' if ' ' in arg else arg for arg in cmd)
            self.progress_updated.emit(-1, f"执行命令: {cmd_str}")
            
            process = subprocess.Popen(
                cmd, 
                stdout=subprocess.PIPE, 
                stderr=subprocess.PIPE, 
                text=True, 
                encoding='utf-8', 
                errors='replace'
            )
            
            stdout_output = []
            stderr_output = []
            
            def read_stdout():
                for line in process.stdout:
                    stdout_output.append(line)
            
            def read_stderr():
                for line in process.stderr:
                    stderr_output.append(line)
            
            stdout_thread = threading.Thread(target=read_stdout, daemon=True)
            stderr_thread = threading.Thread(target=read_stderr, daemon=True)
            
            stdout_thread.start()
            stderr_thread.start()
            
            start_time = time.time()
            
            while process.poll() is None:
                if not self.is_running:
                    process.terminate()
                    try:
                        process.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        process.kill()
                        process.wait()
                    return False, "用户取消操作"
                
                time.sleep(0.1)
                
                # 超时检查（300秒无响应）
                if time.time() - start_time > 300:
                    process.kill()
                    process.wait()
                    return False, f"命令执行超时（5分钟无响应）\n命令: {cmd_str}"
            
            stdout_thread.join(timeout=2)
            stderr_thread.join(timeout=2)
            
            stdout = ''.join(stdout_output)
            stderr = ''.join(stderr_output)
            
            if process.returncode != 0:
                # 查找真正的错误信息（跳过版权信息）
                error_lines = stderr.split('\n')
                actual_error = []
                for line in error_lines:
                    if line and not line.startswith('ffmpeg version') and not line.startswith('Copyright') and not line.startswith('  configuration:') and not line.startswith('  lib'):
                        actual_error.append(line)
                
                error_msg = f"命令执行失败 (返回码: {process.returncode})\n命令: {cmd_str}"
                if actual_error:
                    error_msg += f"\n错误信息: {' '.join(actual_error)[:2000]}"
                else:
                    error_msg += f"\n错误信息: {stderr[:2000]}"
                
                return False, error_msg
            
            return True, stdout
        except Exception as e:
            return False, f"执行错误: {str(e)}\n命令: {' '.join(cmd)}"

    def save_video_with_marks(self, input_video, timestamps, output_video, fps):
        try:
            if not timestamps or not self.use_extract:
                cmd = [
                    'ffmpeg',
                    '-i', input_video,
                    '-c:v', 'copy',
                    '-movflags', '+faststart',
                    '-y',
                    output_video
                ]
                
                if self.keep_audio:
                    insert_pos = cmd.index('-movflags')
                    cmd[insert_pos:insert_pos] = ['-c:a', 'copy']
                else:
                    insert_pos = cmd.index('-movflags')
                    cmd[insert_pos:insert_pos] = ['-an']
                
                success, result = self.run_ffmpeg_command(cmd)
                if not success:
                    return False, result, 0
                
                duration_cmd = ['ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_streams', input_video]
                dur_success, dur_result = self.run_ffmpeg_command(duration_cmd)
                output_frames = 0
                if dur_success:
                    try:
                        info = json.loads(dur_result)
                        for stream in info.get('streams', []):
                            if stream.get('codec_type') == 'video':
                                duration = float(stream.get('duration', 0))
                                if duration == 0:
                                    duration = float(stream.get('duration_ts', 0)) / float(stream.get('time_base', '1/1').split('/')[1])
                                output_frames = int(duration * fps) if fps > 0 else 0
                                break
                    except:
                        output_frames = 0
                
                return True, output_video, output_frames
            
            import tempfile
            import shutil
            
            temp_dir = tempfile.mkdtemp(prefix="VideoFrameExtractor_")
            frames_dir = os.path.join(temp_dir, "frames")
            os.makedirs(frames_dir, exist_ok=True)
            
            select_frames = []
            for ts in timestamps:
                frame_num = int(ts * fps)
                select_frames.append(frame_num)
            select_frames = sorted(set(select_frames))
            
            self.progress_updated.emit(60, f"帧率: {fps:.2f}fps")
            self.progress_updated.emit(60, f"待删除帧: {select_frames}")
            
            if not self.is_running:
                shutil.rmtree(temp_dir)
                return False, "用户取消操作", 0
            
            cmd_extract = [
                'ffmpeg',
                '-i', input_video,
                '-vsync', '0',
                '-f', 'image2',
                '-vcodec', 'png',
                os.path.join(frames_dir, 'frame_%06d.png')
            ]
            success, result = self.run_ffmpeg_command(cmd_extract)
            if not success:
                shutil.rmtree(temp_dir)
                return False, f"提取帧失败: {result}", 0
            
            frame_files = sorted([f for f in os.listdir(frames_dir) if f.startswith('frame_') and f.endswith('.png')])
            original_frame_count = len(frame_files)
            self.progress_updated.emit(65, f"提取帧完成，共 {original_frame_count} 帧")
            
            if not self.is_running:
                shutil.rmtree(temp_dir)
                return False, "用户取消操作", 0
            
            for frame_num in select_frames:
                frame_file = f'frame_{frame_num + 1:06d}.png'
                frame_path = os.path.join(frames_dir, frame_file)
                if os.path.exists(frame_path):
                    os.remove(frame_path)
            
            remaining_frames = sorted([f for f in os.listdir(frames_dir) if f.startswith('frame_') and f.endswith('.png')])
            remaining_count = len(remaining_frames)
            self.progress_updated.emit(70, f"删除 {len(select_frames)} 帧，剩余 {remaining_count} 帧 ({remaining_frames[0] if remaining_count > 0 else 'N/A'} - {remaining_frames[-1] if remaining_count > 0 else 'N/A'})")
            
            if not self.is_running:
                shutil.rmtree(temp_dir)
                return False, "用户取消操作", 0
            
            if remaining_count > 0:
                self.progress_updated.emit(71, "重命名剩余帧...")
                for idx, frame_file in enumerate(remaining_frames):
                    old_path = os.path.join(frames_dir, frame_file)
                    new_name = f'{idx + 1:04d}.png'
                    new_path = os.path.join(frames_dir, new_name)
                    if old_path != new_path:
                        temp_path = os.path.join(frames_dir, f'_temp_{idx + 1:04d}.png')
                        os.rename(old_path, temp_path)
                
                for idx in range(remaining_count):
                    temp_path = os.path.join(frames_dir, f'_temp_{idx + 1:04d}.png')
                    final_path = os.path.join(frames_dir, f'{idx + 1:04d}.png')
                    if os.path.exists(temp_path) and temp_path != final_path:
                        os.rename(temp_path, final_path)
                
                final_frames = sorted([f for f in os.listdir(frames_dir) if f.endswith('.png') and not f.startswith('_')])
                remaining_count = len(final_frames)
                self.progress_updated.emit(72, f"重命名完成，最终帧文件: {remaining_count} 个")
            
            if not self.is_running:
                shutil.rmtree(temp_dir)
                return False, "用户取消操作", 0
            
            output_duration = remaining_count / fps if fps > 0 else original_frame_count / 30.0
            self.progress_updated.emit(72, f"预计时长: {output_duration:.2f}秒")
            
            cmd_assemble = [
                'ffmpeg',
                '-framerate', str(fps),
                '-i', os.path.join(frames_dir, '%04d.png').replace('\\', '/'),
                '-frames:v', str(remaining_count),
                '-c:v', 'libx264',
                '-crf', '18',
                '-preset', 'medium',
                '-r', str(fps),
                '-pix_fmt', 'yuv420p',
                '-movflags', '+faststart',
                '-y',
                output_video
            ]
            success, result = self.run_ffmpeg_command(cmd_assemble)
            if not success:
                shutil.rmtree(temp_dir)
                return False, f"组合视频失败: {result}", 0
            
            if not self.is_running:
                shutil.rmtree(temp_dir)
                return False, "用户取消操作", 0
            
            if self.keep_audio:
                cmd_extract_audio = [
                    'ffmpeg',
                    '-i', input_video,
                    '-vn',
                    '-acodec', 'copy',
                    '-y',
                    os.path.join(temp_dir, 'audio.aac')
                ]
                success, result = self.run_ffmpeg_command(cmd_extract_audio)
                if not success:
                    shutil.rmtree(temp_dir)
                    return False, f"提取音频失败: {result}", 0
                
                if not self.is_running:
                    shutil.rmtree(temp_dir)
                    return False, "用户取消操作", 0
                
                output_temp = os.path.join(temp_dir, 'output_temp.mp4')
                cmd_merge = [
                    'ffmpeg',
                    '-i', output_video,
                    '-i', os.path.join(temp_dir, 'audio.aac'),
                    '-c:v', 'copy',
                    '-c:a', 'copy',
                    '-movflags', '+faststart',
                    '-y',
                    output_temp
                ]
                success, result = self.run_ffmpeg_command(cmd_merge)
                if success:
                    shutil.move(output_temp, output_video)
                else:
                    shutil.rmtree(temp_dir)
                    return False, f"合并音视频失败: {result}", 0
            
            shutil.rmtree(temp_dir)
            return True, output_video, remaining_count
        except Exception as e:
            return False, f"错误: {str(e)}", 0

    def run(self):
        try:
            total_videos = len(self.input_videos)
            success_count = 0
            failed_count = 0

            for idx, input_video in enumerate(self.input_videos):
                if not self.is_running:
                    self.error_occurred.emit("用户取消操作")
                    return

                video_name = os.path.basename(input_video)
                
                if self.is_batch:
                    base_name = os.path.splitext(video_name)[0]
                    output_video = os.path.join(self.output_dir, f"{base_name}_marked.mp4")
                    self.batch_progress.emit(idx + 1, total_videos, video_name)
                    self.progress_updated.emit(int((idx / total_videos) * 100), f"正在处理 [{idx+1}/{total_videos}] {video_name}")
                else:
                    output_video = self.output_dir

                self.progress_updated.emit(10, "正在分析视频...")
                duration, total_frames, fps = self.get_video_info(input_video)
                
                if duration <= 0:
                    self.error_occurred.emit(f"无法获取视频时长: {video_name}")
                    failed_count += 1
                    continue

                self.video_info_ready.emit(duration, total_frames, fps)
                self.progress_updated.emit(20, f"视频时长: {duration:.2f}秒, 总帧数: {total_frames}, 帧率: {fps:.2f}fps")

                success = False
                msg = ""
                output_frames = 0
                
                # 优化：如果只使用截断功能且不使用抽帧，直接截断并输出
                if self.use_trim and not self.use_extract:
                    self.progress_updated.emit(25, f"正在截断视频 ({self.trim_start}-{self.trim_end}秒, {self.trim_mode}模式)...")
                    
                    if self.trim_end > duration:
                        self.error_occurred.emit(f"截断结束时间超过视频时长: {video_name}")
                        failed_count += 1
                        continue
                    
                    if self.trim_start >= self.trim_end:
                        self.error_occurred.emit(f"截断开始时间不能大于等于结束时间: {video_name}")
                        failed_count += 1
                        continue
                    
                    # 直接截断到输出文件，避免中间步骤
                    success, error = self.direct_trim_video(input_video, output_video, duration, fps)
                    if success:
                        trim_duration = self.trim_end - self.trim_start
                        trim_frames = int(trim_duration * fps)
                        output_frames = trim_frames
                        self.progress_updated.emit(60, f"截断完成，时长: {trim_duration:.2f}秒")
                        duration = trim_duration
                    else:
                        self.error_occurred.emit(f"截断失败 {video_name}: {error}")
                        failed_count += 1
                        continue
                else:
                    current_input_video = input_video
                    trim_temp_dir = None
                    
                    if self.use_trim:
                        if self.trim_end > duration:
                            self.error_occurred.emit(f"截断结束时间超过视频时长: {video_name}")
                            failed_count += 1
                            continue
                        
                        if self.trim_start >= self.trim_end:
                            self.error_occurred.emit(f"截断开始时间不能大于等于结束时间: {video_name}")
                            failed_count += 1
                            continue
                        
                        self.progress_updated.emit(25, f"正在截断视频 ({self.trim_start}-{self.trim_end}秒, {self.trim_mode}模式)...")
                        trimmed_video, error = self.trim_video(input_video, None)
                        if error:
                            self.error_occurred.emit(f"截断失败 {video_name}: {error}")
                            failed_count += 1
                            continue
                        
                        current_input_video = trimmed_video
                        trim_temp_dir = os.path.dirname(trimmed_video)
                        
                        trim_duration = self.trim_end - self.trim_start
                        trim_frames = int(trim_duration * fps)
                        self.progress_updated.emit(30, f"截断完成，时长: {trim_duration:.2f}秒")
                        duration = trim_duration
                        
                        self.video_info_ready.emit(duration, trim_frames, fps)
                        self.progress_updated.emit(32, f"截断后视频时长: {duration:.2f}秒, 帧数: {trim_frames}, 帧率: {fps:.2f}fps")

                    if self.use_extract:
                        self.progress_updated.emit(35, f"生成 {self.num_frames} 个随机时间点...")
                        timestamps = self.generate_random_timestamps(duration)
                    else:
                        timestamps = []
                        self.progress_updated.emit(35, "跳过抽帧处理...")
                    
                    self.progress_updated.emit(55, "正在生成视频...")
                    success, msg, output_frames = self.save_video_with_marks(current_input_video, timestamps, output_video, fps)
                    
                    if trim_temp_dir:
                        import shutil
                        try:
                            shutil.rmtree(trim_temp_dir)
                        except:
                            pass
                
                if success:
                    output_duration = output_frames / fps if fps > 0 else 0
                    
                    if self.modify_md5:
                        self.progress_updated.emit(95, "修改视频MD5...")
                        md5_success, md5_error = self._modify_md5(output_video)
                        if not md5_success:
                            self.error_occurred.emit(f"修改MD5失败: {md5_error}")
                    
                    output_md5 = self._calculate_md5(output_video)
                    self.output_video_info.emit(output_duration, output_frames, fps, output_md5)
                    
                    if self.generate_thumbnail:
                        self.progress_updated.emit(97, "生成缩略图...")
                        thumbnail_path = os.path.splitext(output_video)[0] + "_thumb.png"
                        thumb_success, thumb_error = self._generate_thumbnail(output_video, thumbnail_path)
                        if not thumb_success:
                            self.error_occurred.emit(f"生成缩略图失败: {thumb_error}")
                
                if success:
                    self.progress_updated.emit(100, f"完成: {video_name}")
                    success_count += 1
                else:
                    self.error_occurred.emit(f"处理失败 {video_name}: {msg}")
                    failed_count += 1

            if self.is_batch:
                self.progress_updated.emit(100, f"批处理完成! 成功: {success_count}, 失败: {failed_count}")
                self.task_completed.emit(True, f"批处理完成! 成功: {success_count}/{total_videos}, 失败: {failed_count}/{total_videos}", self.output_dir)
            else:
                self.progress_updated.emit(100, "任务完成")
                self.task_completed.emit(True, f"成功生成视频: {output_video}", output_video)

        except Exception as e:
            self.error_occurred.emit(f"执行错误: {str(e)}")

    def stop(self):
        self.is_running = False

class VideoFrameExtractorGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("视频处理工具 - 支持批处理")
        self.setGeometry(100, 100, 1200, 700)
        self.setMinimumSize(800, 500)
        self.setWindowIcon(QIcon())

        self.worker_thread = None
        self.selected_videos = []
        self.current_video_info = {}
        self.preview_dialog = None
        self.video_info_cache = {}
        self.last_log_message = ""
        self.log_dialog = None
        self.log_messages = []
        self.processed_results = []
        self.temp_output_dir = None
        self.settings_manager = SettingsManager()
        
        self.setAcceptDrops(True)
        self.init_ui()

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        main_layout.setSpacing(0)
        main_layout.setContentsMargins(20, 20, 20, 20)

        top_bar = QWidget()
        top_bar_layout = QHBoxLayout(top_bar)
        top_bar_layout.setContentsMargins(0, 0, 0, 0)
        top_bar_layout.setSpacing(15)

        title_label = QLabel("视频处理工具(抽帧/消重/预览播放)")
        title_font = QFont()
        title_font.setPointSize(16)
        title_font.setBold(True)
        title_label.setFont(title_font)
        title_label.setStyleSheet("color: #333;")
        top_bar_layout.addWidget(title_label)

        top_bar_layout.addStretch()

        self.view_log_btn = QPushButton("查看日志")
        self.view_log_btn.setStyleSheet("""
            QPushButton {
                background-color: #f5f5f5; 
                color: #666; 
                font-weight: normal; 
                padding: 6px 16px;
                border: 1px solid #ddd;
                border-radius: 4px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #eee;
                border-color: #ccc;
            }
        """)
        self.view_log_btn.clicked.connect(self.show_log_dialog)
        top_bar_layout.addWidget(self.view_log_btn)

        self.settings_btn = QPushButton("设置")
        self.settings_btn.setStyleSheet("""
            QPushButton {
                background-color: #f5f5f5; 
                color: #666; 
                font-weight: normal; 
                padding: 6px 16px;
                border: 1px solid #ddd;
                border-radius: 4px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #eee;
                border-color: #ccc;
            }
        """)
        self.settings_btn.clicked.connect(self.show_settings_dialog)
        top_bar_layout.addWidget(self.settings_btn)

        main_layout.addWidget(top_bar)

        separator_line = QFrame()
        separator_line.setFrameShape(QFrame.HLine)
        separator_line.setFrameShadow(QFrame.Sunken)
        separator_line.setStyleSheet("color: #ddd;")
        main_layout.addWidget(separator_line)

        mode_bar = QWidget()
        mode_bar.setStyleSheet("""
            QWidget {
                background-color: #f8f9fa;
                border-radius: 6px;
                border: 1px solid #e9ecef;
            }
        """)
        mode_layout = QHBoxLayout(mode_bar)
        mode_layout.setContentsMargins(8, 8, 8, 8)
        mode_layout.setSpacing(0)

        self.single_mode_btn = QPushButton("单视频模式")
        self.single_mode_btn.setCheckable(True)
        self.single_mode_btn.setChecked(True)
        self.single_mode_btn.clicked.connect(self.switch_to_single_mode)
        self.single_mode_btn.setStyleSheet("""
            QPushButton {
                background-color: white;
                color: #333;
                font-weight: bold;
                padding: 10px 28px;
                border: 1px solid #dee2e6;
                border-radius: 4px;
                margin-right: 4px;
                font-size: 13px;
            }
            QPushButton:checked {
                background-color: #1a73e8;
                color: white;
                border-color: #1a73e8;
            }
            QPushButton:hover:not(:checked) {
                background-color: #f1f3f4;
            }
        """)
        mode_layout.addWidget(self.single_mode_btn)

        self.batch_mode_btn = QPushButton("批处理模式")
        self.batch_mode_btn.setCheckable(True)
        self.batch_mode_btn.clicked.connect(self.switch_to_batch_mode)
        self.batch_mode_btn.setStyleSheet("""
            QPushButton {
                background-color: white;
                color: #333;
                font-weight: bold;
                padding: 10px 28px;
                border: 1px solid #dee2e6;
                border-radius: 4px;
                font-size: 13px;
            }
            QPushButton:checked {
                background-color: #1a73e8;
                color: white;
                border-color: #1a73e8;
            }
            QPushButton:hover:not(:checked) {
                background-color: #f1f3f4;
            }
        """)
        mode_layout.addWidget(self.batch_mode_btn)

        main_layout.addWidget(mode_bar)
        main_layout.addSpacing(20)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet("QScrollArea { border: none; }")
        
        content_widget = QWidget()
        content_layout = QVBoxLayout(content_widget)
        content_layout.setSpacing(20)
        content_layout.setContentsMargins(0, 0, 0, 0)

        input_group = QGroupBox("输入设置")
        input_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                color: #333;
                font-size: 14px;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                margin-top: 8px;
                padding-top: 16px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 16px;
                padding: 0 8px 0 8px;
                color: #555;
            }
        """)
        input_layout = QGridLayout(input_group)
        input_layout.setSpacing(10)
        input_layout.setContentsMargins(16, 16, 16, 16)

        input_layout.addWidget(QLabel("视频文件："), 0, 0)
        self.video_path_input = QLineEdit()
        self.video_path_input.setPlaceholderText("请选择视频文件")
        self.video_path_input.setStyleSheet("""
            QLineEdit {
                padding: 8px 12px;
                border: 1px solid #ddd;
                border-radius: 4px;
                font-size: 13px;
                height: 32px;
            }
            QLineEdit:focus {
                border-color: #1a73e8;
                outline: none;
            }
        """)
        input_layout.addWidget(self.video_path_input, 0, 1)
        self.browse_video_btn = QPushButton("添加视频")
        self.browse_video_btn.clicked.connect(self.browse_video)
        self.browse_video_btn.setStyleSheet("""
            QPushButton {
                background-color: #1a73e8;
                color: white;
                font-weight: bold;
                padding: 8px 16px;
                border: none;
                border-radius: 4px;
                font-size: 13px;
                height: 32px;
            }
            QPushButton:hover {
                background-color: #1557b0;
            }
        """)
        input_layout.addWidget(self.browse_video_btn, 0, 2)

        input_layout.addWidget(QLabel("输出目录："), 1, 0)
        self.output_input = QLineEdit()
        self.output_input.setPlaceholderText("请选择输出目录")
        self.output_input.setStyleSheet("""
            QLineEdit {
                padding: 8px 12px;
                border: 1px solid #ddd;
                border-radius: 4px;
                font-size: 13px;
                height: 32px;
            }
            QLineEdit:focus {
                border-color: #1a73e8;
                outline: none;
            }
        """)
        input_layout.addWidget(self.output_input, 1, 1)
        self.browse_output_btn = QPushButton("浏览")
        self.browse_output_btn.clicked.connect(self.browse_output)
        self.browse_output_btn.setStyleSheet("""
            QPushButton {
                background-color: #1a73e8;
                color: white;
                font-weight: bold;
                padding: 8px 16px;
                border: none;
                border-radius: 4px;
                font-size: 13px;
                height: 32px;
            }
            QPushButton:hover {
                background-color: #1557b0;
            }
        """)
        input_layout.addWidget(self.browse_output_btn, 1, 2)

        content_layout.addWidget(input_group)

        self.video_list_group = QGroupBox("已选择的视频文件")
        self.video_list_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                color: #333;
                font-size: 14px;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                margin-top: 8px;
                padding-top: 16px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 16px;
                padding: 0 8px 0 8px;
                color: #555;
            }
        """)
        self.video_list_layout = QVBoxLayout(self.video_list_group)
        self.video_list_layout.setContentsMargins(16, 16, 16, 16)
        self.video_list_layout.setSpacing(12)

        self.video_count_label = QLabel("已添加 0 个视频文件")
        self.video_count_label.setStyleSheet("color: #666; font-size: 12px;")
        self.video_list_layout.addWidget(self.video_count_label)

        self.video_list = QListWidget()
        self.video_list.setMinimumHeight(150)
        self.video_list.setStyleSheet("""
            QListWidget {
                border: 2px dashed #ccc;
                border-radius: 4px;
                padding: 8px;
                font-size: 13px;
                background-color: #fafafa;
            }
            QListWidget:hover {
                border-color: #1a73e8;
                background-color: #f5f9ff;
            }
            QListWidget::item {
                padding: 4px 8px;
                border-radius: 2px;
                background-color: white;
            }
            QListWidget::item:hover {
                background-color: #f5f5f5;
            }
            QListWidget::item:selected {
                background-color: #e3f2fd;
                color: #1a73e8;
            }
        """)
        self.video_list.setAcceptDrops(True)
        self.video_list.currentItemChanged.connect(self.on_video_selected)
        self.video_list.itemDoubleClicked.connect(self.on_video_double_clicked)
        self.video_list.dragEnterEvent = self.video_list_drag_enter_event
        self.video_list.dragMoveEvent = self.video_list_drag_move_event
        self.video_list.dropEvent = self.video_list_drop_event
        self.video_list_layout.addWidget(self.video_list)
        
        self.drag_hint_label = QLabel("💡 提示：将视频文件拖拽到此处添加")
        self.drag_hint_label.setStyleSheet("color: #999; font-size: 12px; text-align: center;")
        self.drag_hint_label.setAlignment(Qt.AlignCenter)
        self.video_list_layout.addWidget(self.drag_hint_label)
        
        button_layout = QHBoxLayout()
        button_layout.setSpacing(16)
        button_layout.setContentsMargins(0, 0, 0, 0)
        button_layout.addStretch()
        
        self.remove_selected_btn = QPushButton("删除选中")
        self.remove_selected_btn.clicked.connect(self.remove_selected_video)
        self.remove_selected_btn.setStyleSheet("""
            QPushButton {
                background-color: #f5f5f5;
                color: #666;
                font-weight: normal;
                padding: 8px 20px;
                border: 1px solid #ddd;
                border-radius: 4px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #eee;
                border-color: #ccc;
            }
        """)
        button_layout.addWidget(self.remove_selected_btn)
        
        self.clear_list_btn = QPushButton("清空列表")
        self.clear_list_btn.clicked.connect(self.clear_video_list)
        self.clear_list_btn.setStyleSheet("""
            QPushButton {
                background-color: #f5f5f5;
                color: #666;
                font-weight: normal;
                padding: 8px 20px;
                border: 1px solid #ddd;
                border-radius: 4px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #eee;
                border-color: #ccc;
            }
        """)
        button_layout.addWidget(self.clear_list_btn)
        
        button_layout.addStretch()
        self.video_list_layout.addLayout(button_layout)
        content_layout.addWidget(self.video_list_group)

        info_group = QGroupBox("视频信息")
        info_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                color: #333;
                font-size: 14px;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                margin-top: 8px;
                padding-top: 16px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 16px;
                padding: 0 8px 0 8px;
                color: #555;
            }
        """)
        info_layout = QVBoxLayout(info_group)
        info_layout.setContentsMargins(16, 16, 16, 16)
        info_layout.setSpacing(12)

        original_info_label = QLabel("原视频信息：")
        original_info_label.setStyleSheet("font-weight: bold; color: #333; font-size: 13px;")
        info_layout.addWidget(original_info_label)

        original_info_row = QWidget()
        original_info_row_layout = QHBoxLayout(original_info_row)
        original_info_row_layout.setSpacing(20)

        self.duration_label = QLabel("时长：--")
        self.duration_label.setStyleSheet("color: #555; font-size: 13px;")
        original_info_row_layout.addWidget(self.duration_label)

        original_info_row_layout.addWidget(QLabel("|"))

        self.total_frames_label = QLabel("总帧数：--")
        self.total_frames_label.setStyleSheet("color: #555; font-size: 13px;")
        original_info_row_layout.addWidget(self.total_frames_label)

        original_info_row_layout.addWidget(QLabel("|"))

        self.fps_label = QLabel("帧率：--")
        self.fps_label.setStyleSheet("color: #555; font-size: 13px;")
        original_info_row_layout.addWidget(self.fps_label)

        info_layout.addWidget(original_info_row)

        md5_info_row = QWidget()
        md5_info_row_layout = QHBoxLayout(md5_info_row)
        md5_info_row_layout.setSpacing(10)
        md5_info_row_layout.setAlignment(Qt.AlignLeft)

        md5_label = QLabel("MD5：")
        md5_label.setStyleSheet("color: #555; font-size: 13px;")
        md5_info_row_layout.addWidget(md5_label)

        self.md5_label = QLabel("--")
        self.md5_label.setStyleSheet("color: #666; font-size: 12px; font-family: monospace;")
        self.md5_label.setToolTip("视频文件的MD5标识")
        self.md5_label.setAlignment(Qt.AlignLeft)
        md5_info_row_layout.addWidget(self.md5_label)

        info_layout.addWidget(md5_info_row)

        separator = QFrame()
        separator.setFrameShape(QFrame.HLine)
        separator.setFrameShadow(QFrame.Sunken)
        separator.setStyleSheet("color: #eee;")
        info_layout.addWidget(separator)

        output_info_label = QLabel("处理后视频信息：")
        output_info_label.setStyleSheet("font-weight: bold; color: #1a73e8; font-size: 13px;")
        info_layout.addWidget(output_info_label)

        output_info_row = QWidget()
        output_info_row_layout = QHBoxLayout(output_info_row)
        output_info_row_layout.setSpacing(20)

        self.output_duration_label = QLabel("时长：--")
        self.output_duration_label.setStyleSheet("color: #1a73e8; font-size: 13px;")
        output_info_row_layout.addWidget(self.output_duration_label)

        output_info_row_layout.addWidget(QLabel("|"))

        self.output_total_frames_label = QLabel("总帧数：--")
        self.output_total_frames_label.setStyleSheet("color: #1a73e8; font-size: 13px;")
        output_info_row_layout.addWidget(self.output_total_frames_label)

        output_info_row_layout.addWidget(QLabel("|"))

        self.output_fps_label = QLabel("帧率：--")
        self.output_fps_label.setStyleSheet("color: #1a73e8; font-size: 13px;")
        output_info_row_layout.addWidget(self.output_fps_label)

        info_layout.addWidget(output_info_row)

        output_md5_row = QWidget()
        output_md5_row_layout = QHBoxLayout(output_md5_row)
        output_md5_row_layout.setSpacing(10)
        output_md5_row_layout.setAlignment(Qt.AlignLeft)

        output_md5_label_title = QLabel("MD5：")
        output_md5_label_title.setStyleSheet("color: #1a73e8; font-size: 13px;")
        output_md5_row_layout.addWidget(output_md5_label_title)

        self.output_md5_label = QLabel("--")
        self.output_md5_label.setStyleSheet("color: #1a73e8; font-size: 12px; font-family: monospace;")
        self.output_md5_label.setToolTip("处理后视频文件的MD5标识")
        self.output_md5_label.setAlignment(Qt.AlignLeft)
        output_md5_row_layout.addWidget(self.output_md5_label)

        info_layout.addWidget(output_md5_row)

        content_layout.addWidget(info_group)

        param_group = QGroupBox("抽取参数")
        param_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                color: #333;
                font-size: 14px;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                margin-top: 8px;
                padding-top: 16px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 16px;
                padding: 0 8px 0 8px;
                color: #555;
            }
        """)
        param_layout = QVBoxLayout(param_group)
        param_layout.setContentsMargins(16, 16, 16, 16)
        param_layout.setSpacing(10)

        self.use_extract_checkbox = QCheckBox("启用抽帧处理")
        self.use_extract_checkbox.setChecked(True)
        self.use_extract_checkbox.stateChanged.connect(self.on_extract_enabled_changed)
        self.use_extract_checkbox.setStyleSheet("color: #333; font-size: 13px;")
        param_layout.addWidget(self.use_extract_checkbox)

        param_row = QWidget()
        param_row_layout = QHBoxLayout(param_row)
        param_row_layout.setSpacing(8)

        param_row_layout.addWidget(QLabel("抽取帧数："))

        self.num_frames_spin = QSpinBox()
        self.num_frames_spin.setRange(1, 100)
        self.num_frames_spin.setValue(5)
        self.num_frames_spin.setStyleSheet("""
            QSpinBox {
                padding: 6px 8px;
                border: 1px solid #ddd;
                border-radius: 4px;
                font-size: 13px;
                width: 80px;
            }
            QSpinBox:focus {
                border-color: #1a73e8;
                outline: none;
            }
        """)
        self.num_frames_spin.valueChanged.connect(self.on_num_frames_changed)
        param_row_layout.addWidget(self.num_frames_spin)

        param_row_layout.addWidget(QLabel("帧"))
        param_row_layout.addStretch()

        param_layout.addWidget(param_row)

        hint_label = QLabel("抽取帧数范围：1 - 视频总帧数")
        hint_label.setStyleSheet("color: #999; font-size: 12px;")
        param_layout.addWidget(hint_label)

        content_layout.addWidget(param_group)

        trim_group = QGroupBox("视频截断")
        trim_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                color: #333;
                font-size: 14px;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                margin-top: 8px;
                padding-top: 16px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 16px;
                padding: 0 8px 0 8px;
                color: #555;
            }
        """)
        trim_layout = QGridLayout(trim_group)
        trim_layout.setContentsMargins(16, 16, 16, 16)
        trim_layout.setSpacing(10)

        self.use_trim_checkbox = QCheckBox("启用视频截断")
        self.use_trim_checkbox.stateChanged.connect(self.on_trim_enabled_changed)
        self.use_trim_checkbox.setStyleSheet("color: #333; font-size: 13px;")
        trim_layout.addWidget(self.use_trim_checkbox, 0, 0, 1, 2)

        trim_layout.addWidget(QLabel("开始时间(秒)："), 1, 0)
        self.trim_start_spin = QSpinBox()
        self.trim_start_spin.setRange(0, 36000)
        self.trim_start_spin.setValue(0)
        self.trim_start_spin.setEnabled(False)
        self.trim_start_spin.setStyleSheet("""
            QSpinBox {
                padding: 6px 8px;
                border: 1px solid #ddd;
                border-radius: 4px;
                font-size: 13px;
                width: 120px;
            }
            QSpinBox:focus {
                border-color: #1a73e8;
                outline: none;
            }
            QSpinBox:disabled {
                background-color: #f5f5f5;
                color: #999;
            }
        """)
        trim_layout.addWidget(self.trim_start_spin, 1, 1)

        trim_layout.addWidget(QLabel("结束时间(秒)："), 2, 0)
        self.trim_end_spin = QSpinBox()
        self.trim_end_spin.setRange(0, 36000)
        self.trim_end_spin.setValue(60)
        self.trim_end_spin.setEnabled(False)
        self.trim_end_spin.setStyleSheet("""
            QSpinBox {
                padding: 6px 8px;
                border: 1px solid #ddd;
                border-radius: 4px;
                font-size: 13px;
                width: 120px;
            }
            QSpinBox:focus {
                border-color: #1a73e8;
                outline: none;
            }
            QSpinBox:disabled {
                background-color: #f5f5f5;
                color: #999;
            }
        """)
        trim_layout.addWidget(self.trim_end_spin, 2, 1)

        trim_layout.addWidget(QLabel("截断模式："), 3, 0)
        self.trim_mode_combo = QComboBox()
        self.trim_mode_combo.addItem("快速模式 (Copy)", "copy")
        self.trim_mode_combo.addItem("精确模式 (Re-encode)", "reencode")
        self.trim_mode_combo.setEnabled(False)
        self.trim_mode_combo.setStyleSheet("""
            QComboBox {
                padding: 6px 8px;
                border: 1px solid #ddd;
                border-radius: 4px;
                font-size: 13px;
                min-width: 150px;
            }
            QComboBox:focus {
                border-color: #1a73e8;
                outline: none;
            }
            QComboBox:disabled {
                background-color: #f5f5f5;
                color: #999;
            }
        """)
        trim_layout.addWidget(self.trim_mode_combo, 3, 1)

        self.trim_start_spin.valueChanged.connect(self.update_estimated_output_info)
        self.trim_end_spin.valueChanged.connect(self.update_estimated_output_info)

        content_layout.addWidget(trim_group)

        extra_group = QGroupBox("高级选项")
        extra_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                color: #333;
                font-size: 14px;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                margin-top: 8px;
                padding-top: 16px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 16px;
                padding: 0 8px 0 8px;
                color: #555;
            }
        """)
        extra_layout = QVBoxLayout(extra_group)
        extra_layout.setContentsMargins(16, 16, 16, 16)
        extra_layout.setSpacing(10)

        self.modify_md5_checkbox = QCheckBox("生成后修改视频MD5（用于消重）")
        self.modify_md5_checkbox.setStyleSheet("color: #333; font-size: 13px;")
        extra_layout.addWidget(self.modify_md5_checkbox)

        self.keep_audio_checkbox = QCheckBox("保留原声音频")
        self.keep_audio_checkbox.setChecked(True)
        self.keep_audio_checkbox.setStyleSheet("color: #333; font-size: 13px;")
        extra_layout.addWidget(self.keep_audio_checkbox)

        content_layout.addWidget(extra_group)

        control_group = QGroupBox("操作控制")
        control_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                color: #333;
                font-size: 14px;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                margin-top: 8px;
                padding-top: 16px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 16px;
                padding: 0 8px 0 8px;
                color: #555;
            }
        """)
        control_layout = QHBoxLayout(control_group)
        control_layout.setSpacing(12)
        control_layout.setContentsMargins(16, 16, 16, 16)

        self.preview_btn = QPushButton("预览帧")
        self.preview_btn.setStyleSheet("""
            QPushButton {
                background-color: #2196F3;
                color: white;
                font-weight: bold;
                padding: 10px 22px;
                border: none;
                border-radius: 4px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #1976D2;
            }
            QPushButton:disabled {
                background-color: #90CAF9;
            }
        """)
        self.preview_btn.clicked.connect(self.preview_frames)
        control_layout.addWidget(self.preview_btn)

        self.start_btn = QPushButton("开始处理")
        self.start_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                font-weight: bold;
                padding: 10px 32px;
                border: none;
                border-radius: 4px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #388E3C;
            }
            QPushButton:disabled {
                background-color: #A5D6A7;
            }
        """)
        self.start_btn.clicked.connect(self.start_extraction)
        control_layout.addWidget(self.start_btn)

        self.stop_btn = QPushButton("取消")
        self.stop_btn.setStyleSheet("""
            QPushButton {
                background-color: #f44336;
                color: white;
                font-weight: bold;
                padding: 10px 22px;
                border: none;
                border-radius: 4px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #D32F2F;
            }
            QPushButton:disabled {
                background-color: #EF9A9A;
            }
        """)
        self.stop_btn.clicked.connect(self.stop_extraction)
        self.stop_btn.setEnabled(False)
        control_layout.addWidget(self.stop_btn)

        self.reset_btn = QPushButton("重置")
        self.reset_btn.setStyleSheet("""
            QPushButton {
                background-color: #757575;
                color: white;
                font-weight: bold;
                padding: 10px 22px;
                border: none;
                border-radius: 4px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: #616161;
            }
        """)
        self.reset_btn.clicked.connect(self.reset)
        control_layout.addWidget(self.reset_btn)

        control_layout.addStretch()

        content_layout.addWidget(control_group)

        progress_group = QGroupBox("处理进度")
        progress_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                color: #333;
                font-size: 14px;
                border: 1px solid #e0e0e0;
                border-radius: 8px;
                margin-top: 8px;
                padding-top: 16px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 16px;
                padding: 0 8px 0 8px;
                color: #555;
            }
        """)
        progress_layout = QVBoxLayout(progress_group)
        progress_layout.setContentsMargins(16, 16, 16, 16)
        progress_layout.setSpacing(10)

        progress_row = QWidget()
        progress_row_layout = QHBoxLayout(progress_row)
        progress_row_layout.setSpacing(10)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                height: 10px;
                border-radius: 5px;
                background-color: #e0e0e0;
            }
            QProgressBar::chunk {
                background-color: #1a73e8;
                border-radius: 5px;
            }
        """)
        progress_row_layout.addWidget(self.progress_bar)

        self.progress_percent_label = QLabel("0%")
        self.progress_percent_label.setStyleSheet("font-weight: bold; color: #333; font-size: 13px;")
        progress_row_layout.addWidget(self.progress_percent_label)

        progress_layout.addWidget(progress_row)

        self.status_label = QLabel("准备就绪")
        self.status_label.setStyleSheet("color: #4CAF50; font-size: 13px;")
        progress_layout.addWidget(self.status_label)

        self.batch_status_label = QLabel("")
        self.batch_status_label.setStyleSheet("color: #999; font-size: 12px;")
        progress_layout.addWidget(self.batch_status_label)

        content_layout.addWidget(progress_group)

        content_layout.addStretch()

        scroll_area.setWidget(content_widget)
        main_layout.addWidget(scroll_area)
        
        self.switch_to_single_mode()

    def switch_to_single_mode(self):
        self.single_mode_btn.setChecked(True)
        self.batch_mode_btn.setChecked(False)
        self.video_list_group.hide()
        self.output_input.setPlaceholderText("请选择输出视频文件")
        self.video_count_label.hide()
        self.browse_video_btn.setText("浏览")
        self.selected_videos = []
        self.update_video_count()

    def switch_to_batch_mode(self):
        self.batch_mode_btn.setChecked(True)
        self.single_mode_btn.setChecked(False)
        self.video_list_group.show()
        self.output_input.setPlaceholderText("请选择输出目录")
        self.video_count_label.show()
        self.browse_video_btn.setText("添加视频")
        self.update_video_count()

    def browse_video(self):
        if self.batch_mode_btn.isChecked():
            try:
                file_paths, _ = QFileDialog.getOpenFileNames(
                    self, "选择多个视频文件", "",
                    "视频文件 (*.mp4 *.avi *.mov *.mkv *.flv *.wmv);;所有文件 (*.*)"
                )
                
                if file_paths and len(file_paths) > 0:
                    self.process_dropped_files(file_paths)
                    
            except Exception as e:
                QMessageBox.warning(self, "警告", f"添加视频文件失败: {str(e)}")
        else:
            file_path, _ = QFileDialog.getOpenFileName(
                self, "选择视频文件", "",
                "视频文件 (*.mp4 *.avi *.mov *.mkv *.flv *.wmv);;所有文件 (*.*)"
            )
            if file_path:
                self.video_path_input.setText(file_path)
                self.auto_fill_output_name(file_path)
                self.async_update_video_info(file_path)
    
    def process_dropped_files(self, file_paths):
        added_count = 0
        skipped_count = 0
        for path in file_paths:
            if os.path.exists(path):
                if path not in self.selected_videos:
                    self.selected_videos.append(path)
                    added_count += 1
                else:
                    skipped_count += 1
        
        self.update_video_list()
        self.update_video_count()
        
        if skipped_count > 0:
            QMessageBox.information(self, "提示", 
                f"已添加 {added_count} 个视频文件，跳过 {skipped_count} 个重复文件")
    
    def video_list_drag_enter_event(self, event):
        if event.mimeData().hasUrls():
            self.video_list.setStyleSheet("""
                QListWidget {
                    border: 2px dashed #1a73e8;
                    border-radius: 4px;
                    padding: 8px;
                    font-size: 13px;
                    background-color: #e3f2fd;
                }
                QListWidget::item {
                    padding: 4px 8px;
                    border-radius: 2px;
                    background-color: white;
                }
                QListWidget::item:hover {
                    background-color: #f5f5f5;
                }
                QListWidget::item:selected {
                    background-color: #e3f2fd;
                    color: #1a73e8;
                }
            """)
            event.acceptProposedAction()
    
    def video_list_drag_move_event(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
    
    def video_list_drop_event(self, event):
        self.video_list.setStyleSheet("""
            QListWidget {
                border: 2px dashed #ccc;
                border-radius: 4px;
                padding: 8px;
                font-size: 13px;
                background-color: #fafafa;
            }
            QListWidget:hover {
                border-color: #1a73e8;
                background-color: #f5f9ff;
            }
            QListWidget::item {
                padding: 4px 8px;
                border-radius: 2px;
                background-color: white;
            }
            QListWidget::item:hover {
                background-color: #f5f5f5;
            }
            QListWidget::item:selected {
                background-color: #e3f2fd;
                color: #1a73e8;
            }
        """)
        
        if event.mimeData().hasUrls():
            event.setDropAction(Qt.CopyAction)
            event.accept()
            
            file_paths = []
            for url in event.mimeData().urls():
                file_path = url.toLocalFile()
                if file_path and os.path.isfile(file_path):
                    file_paths.append(file_path)
            
            if file_paths:
                self.process_dropped_files(file_paths)
        else:
            event.ignore()
    
    def dragEnterEvent(self, event):
        if not self.batch_mode_btn.isChecked() and event.mimeData().hasUrls():
            event.acceptProposedAction()
    
    def dragMoveEvent(self, event):
        if not self.batch_mode_btn.isChecked() and event.mimeData().hasUrls():
            event.acceptProposedAction()
    
    def dropEvent(self, event):
        if not self.batch_mode_btn.isChecked() and event.mimeData().hasUrls():
            event.setDropAction(Qt.CopyAction)
            event.accept()
            
            file_paths = []
            for url in event.mimeData().urls():
                file_path = url.toLocalFile()
                if file_path and os.path.isfile(file_path):
                    file_paths.append(file_path)
            
            if file_paths:
                if len(file_paths) > 0:
                    file_path = file_paths[0]
                    self.video_path_input.setText(file_path)
                    self.auto_fill_output_name(file_path)
                    self.async_update_video_info(file_path)
                    
                    if len(file_paths) > 1:
                        QMessageBox.information(self, "提示", 
                            f"已选择第一个文件，其余 {len(file_paths) - 1} 个文件已忽略。如需批量处理，请切换到批处理模式。")
        else:
            event.ignore()
    
    def async_update_video_info(self, video_path):
        if video_path in self.video_info_cache:
            self.update_video_info(video_path)
            return
        
        self.status_label.setText("正在加载视频信息...")
        
        try:
            self.video_info_worker = VideoInfoWorker(video_path)
            self.video_info_worker.video_info_ready.connect(self.on_video_info_ready)
            self.video_info_worker.error_occurred.connect(self.on_video_info_error)
            self.video_info_worker.start()
        except Exception as e:
            self.add_log(f"创建视频信息获取线程失败: {str(e)}")
            self.status_label.setText("准备就绪")
    
    def on_video_info_ready(self, video_path, duration, total_frames, fps):
        md5_hash = self.calculate_file_md5(video_path)
        self.video_info_cache[video_path] = {
            'duration': duration,
            'total_frames': total_frames,
            'fps': fps,
            'md5': md5_hash
        }
        self.update_video_info(video_path)
        self.status_label.setText("视频信息加载完成")
    
    def on_video_info_error(self, message):
        self.add_log(message)
        self.status_label.setText("准备就绪")

    def on_trim_enabled_changed(self, state):
        enabled = state == Qt.Checked
        self.trim_start_spin.setEnabled(enabled)
        self.trim_end_spin.setEnabled(enabled)
        self.trim_mode_combo.setEnabled(enabled)
        self.update_estimated_output_info()

    def on_extract_enabled_changed(self, state):
        enabled = state == Qt.Checked
        self.num_frames_spin.setEnabled(enabled)
        self.update_estimated_output_info()

    def browse_output(self):
        if self.batch_mode_btn.isChecked():
            dir_path = QFileDialog.getExistingDirectory(self, "选择输出目录")
            if dir_path:
                self.output_input.setText(dir_path)
        else:
            input_path = self.video_path_input.text()
            default_name = self.output_input.text() or "marked_video.mp4"
            
            file_path, _ = QFileDialog.getSaveFileName(
                self, "选择输出视频文件", default_name,
                "MP4视频 (*.mp4);;AVI视频 (*.avi);;MOV视频 (*.mov);;所有文件 (*.*)"
            )
            if file_path:
                self.output_input.setText(file_path)

    def auto_fill_output_name(self, input_path):
        if input_path and not self.batch_mode_btn.isChecked():
            base_name = os.path.splitext(os.path.basename(input_path))[0]
            output_name = f"{base_name}_marked.mp4"
            self.output_input.setText(output_name)

    def update_video_list(self):
        self.video_list.clear()
        for video in self.selected_videos:
            item = QListWidgetItem(os.path.basename(video))
            item.setToolTip(video)
            self.video_list.addItem(item)

    def remove_selected_video(self):
        current_item = self.video_list.currentItem()
        if current_item:
            video_path = current_item.toolTip()
            if video_path in self.selected_videos:
                self.selected_videos.remove(video_path)
                self.update_video_list()
                self.update_video_count()
                self.add_log(f"已移除: {os.path.basename(video_path)}")
    
    def clear_video_list(self):
        self.selected_videos.clear()
        self.update_video_list()
        self.update_video_count()

    def update_video_count(self):
        count = len(self.selected_videos) if self.batch_mode_btn.isChecked() else 1 if self.video_path_input.text() else 0
        self.video_count_label.setText(f"待处理视频: {count}")

    def on_num_frames_changed(self, value):
        if self.video_path_input.text():
            self.update_video_info(self.video_path_input.text())
        elif self.batch_mode_btn.isChecked() and self.video_list.currentItem():
            video_path = self.video_list.currentItem().toolTip()
            if video_path:
                self.update_video_info(video_path)

    def on_video_selected(self, current, previous):
        try:
            if current and self.batch_mode_btn.isChecked():
                video_path = current.toolTip()
                if video_path and os.path.exists(video_path):
                    self.async_update_video_info(video_path)
                elif video_path:
                    self.add_log(f"视频文件不存在: {video_path}")
        except Exception as e:
            import traceback

    def on_video_double_clicked(self, item):
        video_path = item.toolTip()
        if video_path and os.path.exists(video_path):
            self.add_log(f"双击预览视频: {video_path}")
            self.open_video_with_vlc(video_path)
        else:
            self.add_log(f"视频文件不存在: {video_path}")
    
    def open_video_with_vlc(self, video_path):
        import subprocess
        import os
        import shlex
        
        vlc_paths = [
            r"G:\VLC\vlc.exe",
            r"C:\Program Files\VideoLAN\VLC\vlc.exe",
            r"C:\Program Files (x86)\VideoLAN\VLC\vlc.exe",
        ]
        
        vlc_exe = None
        for path in vlc_paths:
            if os.path.exists(path):
                vlc_exe = path
                break
        
        if not vlc_exe:
            self.add_log("未找到 VLC 播放器，使用系统默认播放器")
            try:
                os.startfile(video_path)
                self.add_log("视频已使用系统默认播放器打开")
            except Exception as e:
                self.add_log(f"打开视频失败: {str(e)}")
                QMessageBox.warning(self, "警告", f"无法打开视频文件: {str(e)}")
            return
        
        video_path_normalized = os.path.normpath(video_path)
        
        self.add_log(f"VLC路径: {vlc_exe}")
        self.add_log(f"视频路径: {video_path_normalized}")
        
        try:
            cmd = [vlc_exe, '--play-and-exit', video_path_normalized]
            self.add_log(f"执行命令: {' '.join(cmd)}")
            
            startupinfo = None
            if os.name == 'nt':
                startupinfo = subprocess.STARTUPINFO()
                startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
                startupinfo.wShowWindow = 1
            
            subprocess.Popen(cmd, startupinfo=startupinfo)
            self.add_log(f"使用 VLC 打开视频: {os.path.basename(video_path)}")
        except Exception as e:
            self.add_log(f"启动 VLC 失败: {str(e)}")
            import traceback
            self.add_log(f"错误详情: {traceback.format_exc()}")
            try:
                os.startfile(video_path)
                self.add_log("已回退到系统默认播放器")
            except Exception as e2:
                self.add_log(f"打开视频失败: {str(e2)}")
                QMessageBox.warning(self, "警告", f"无法打开视频文件: {str(e2)}")

    def preview_video(self):
        self.add_log("=== 预览原视频 ===")
        
        video_path = None
        
        if self.batch_mode_btn.isChecked():
            self.add_log("批处理模式")
            current_item = self.video_list.currentItem()
            if current_item:
                video_path = current_item.toolTip()
                self.add_log(f"选中的视频: {video_path}")
            else:
                self.add_log("没有选中视频")
                QMessageBox.warning(self, "警告", "请先选择要预览的视频")
                return
        else:
            self.add_log("单视频模式")
            video_path = self.video_path_input.text()
            self.add_log(f"输入框中的视频: {video_path}")
        
        if not video_path:
            self.add_log("视频路径为空")
            QMessageBox.warning(self, "警告", "请选择有效的视频文件")
            return
        
        if not os.path.exists(video_path):
            self.add_log(f"视频文件不存在: {video_path}")
            QMessageBox.warning(self, "警告", "请选择有效的视频文件")
            return
        
        self.add_log(f"准备预览视频: {video_path}")
        self.open_video_with_vlc(video_path)
    
    def preview_frames(self, video_path=None, num_frames=None):
        self.add_log("=== 预览帧开始 ===")
        
        input_video = None
        
        if self.batch_mode_btn.isChecked():
            current_item = self.video_list.currentItem()
            if current_item:
                input_video = str(current_item.toolTip())
            else:
                QMessageBox.warning(self, "警告", "请先选择一个视频文件")
                return
        else:
            input_video = str(self.video_path_input.text()).strip()
        
        self.add_log(f"预览帧 - 获取路径: '{input_video}'")
        
        if not input_video:
            QMessageBox.warning(self, "警告", "请选择视频文件")
            return
            
        if not os.path.exists(input_video):
            QMessageBox.warning(self, "警告", f"视频文件不存在: {input_video}")
            return
        
        if num_frames is None:
            num_frames = self.num_frames_spin.value()
        
        try:
            duration = 0
            fps = 30.0
            
            if input_video in self.video_info_cache:
                cached_info = self.video_info_cache[input_video]
                duration = cached_info['duration']
                fps = cached_info['fps']
                self.add_log("使用缓存的视频时长信息")
            else:
                cmd = [
                    'ffprobe',
                    '-v', 'quiet',
                    '-print_format', 'json',
                    '-show_streams',
                    input_video
                ]
                result = subprocess.run(cmd, capture_output=True, text=True, check=True, encoding='utf-8', errors='replace')
                info = json.loads(result.stdout)
                
                for stream in info.get('streams', []):
                    if stream.get('codec_type') == 'video':
                        duration = float(stream.get('duration', 0))
                        if duration == 0:
                            duration = float(stream.get('duration_ts', 0)) / float(stream.get('time_base', '1/1').split('/')[1])
                        r_frame_rate = stream.get('r_frame_rate', '30/1')
                        if '/' in r_frame_rate:
                            num, denom = r_frame_rate.split('/')
                            fps = float(num) / float(denom)
                        else:
                            fps = float(r_frame_rate)
                        break
            
            if duration <= 0:
                QMessageBox.warning(self, "警告", "无法获取视频时长")
                return
            
            timestamps = []
            for _ in range(num_frames):
                timestamp = random.uniform(0, duration)
                timestamps.append(timestamp)
            timestamps.sort()
            
            import tempfile
            temp_dir = tempfile.mkdtemp(prefix="VideoFrameExtractor_")
            
            frame_paths = []
            select_expressions = []
            for i, ts in enumerate(timestamps):
                frame_paths.append(os.path.join(temp_dir, f"preview_frame_{i+1}.jpg"))
                frame_num = int(ts * fps)
                select_expressions.append(f"eq(n\\,{frame_num})")
            
            select_filter = '+'.join(select_expressions)
            
            cmd = [
                'ffmpeg',
                '-i', input_video,
                '-vf', f'select={select_filter}',
                '-vsync', 'vfr',
                '-q:v', '2',
                '-y',
                os.path.join(temp_dir, 'preview_frame_%d.jpg')
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
            self.add_log(f"预览帧提取命令执行完成，返回码: {result.returncode}")
            
            if result.returncode != 0:
                self.add_log(f"预览帧提取失败: {result.stderr}")
                QMessageBox.warning(self, "警告", "未能抽取任何帧")
                return
            
            existing_frame_paths = []
            for i in range(1, num_frames + 1):
                frame_path = os.path.join(temp_dir, f"preview_frame_{i}.jpg")
                if os.path.exists(frame_path):
                    existing_frame_paths.append(frame_path)
            
            if not existing_frame_paths:
                QMessageBox.warning(self, "警告", "未能抽取任何帧")
                return
            
            if not self.preview_dialog:
                self.preview_dialog = FramePreviewDialog(self)
            
            self.preview_dialog.set_frames(input_video, timestamps, existing_frame_paths)
            
        except Exception as e:
            self.add_log(f"预览帧 - 错误: {str(e)}")
            QMessageBox.critical(self, "错误", f"预览失败: {str(e)}")
    
    def preview_video(self):
        if not VLC_AVAILABLE:
            QMessageBox.warning(self, "警告", "未安装VLC播放器库，请安装 python-vlc")
            return
        
        input_video = None
        
        if self.batch_mode_btn.isChecked():
            selected_items = self.video_list.selectedItems()
            if selected_items:
                input_video = selected_items[0].data(Qt.UserRole)
            else:
                QMessageBox.warning(self, "警告", "请先选择要预览的视频文件")
                return
        else:
            input_video = self.video_path_input.text()
            if not input_video or not os.path.exists(input_video):
                QMessageBox.warning(self, "警告", "请先选择视频文件")
                return
        
        if not os.path.exists(input_video):
            QMessageBox.warning(self, "警告", "视频文件不存在")
            return
        
        if not hasattr(self, 'video_player_dialog') or self.video_player_dialog is None:
            self.video_player_dialog = VideoPlayerDialog(self)
        
        self.video_player_dialog.play_video(input_video)
        self.video_player_dialog.show()
    
    def regenerate_preview_frames(self, video_path, num_frames, dialog):
        self.add_log("=== 重新生成预览帧 ===")
        
        if not video_path or not os.path.exists(video_path):
            QMessageBox.warning(self, "警告", "视频文件不存在")
            return
        
        if num_frames is None:
            num_frames = self.num_frames_spin.value()
        
        try:
            duration = 0
            fps = 30.0
            
            if video_path in self.video_info_cache:
                cached_info = self.video_info_cache[video_path]
                duration = cached_info['duration']
                fps = cached_info['fps']
            else:
                cmd = [
                    'ffprobe',
                    '-v', 'quiet',
                    '-print_format', 'json',
                    '-show_streams',
                    video_path
                ]
                result = subprocess.run(cmd, capture_output=True, text=True, check=True, encoding='utf-8', errors='replace')
                info = json.loads(result.stdout)
                
                for stream in info.get('streams', []):
                    if stream.get('codec_type') == 'video':
                        duration = float(stream.get('duration', 0))
                        if duration == 0:
                            duration = float(stream.get('duration_ts', 0)) / float(stream.get('time_base', '1/1').split('/')[1])
                        r_frame_rate = stream.get('r_frame_rate', '30/1')
                        if '/' in r_frame_rate:
                            num, denom = r_frame_rate.split('/')
                            fps = float(num) / float(denom)
                        else:
                            fps = float(r_frame_rate)
                        break
            
            if duration <= 0:
                QMessageBox.warning(self, "警告", "无法获取视频时长")
                return
            
            timestamps = []
            for _ in range(num_frames):
                timestamp = random.uniform(0, duration)
                timestamps.append(timestamp)
            timestamps.sort()
            
            import tempfile
            temp_dir = tempfile.mkdtemp(prefix="VideoFrameExtractor_")
            
            frame_paths = []
            select_expressions = []
            for i, ts in enumerate(timestamps):
                frame_paths.append(os.path.join(temp_dir, f"preview_frame_{i+1}.jpg"))
                frame_num = int(ts * fps)
                select_expressions.append(f"eq(n\\,{frame_num})")
            
            select_filter = '+'.join(select_expressions)
            
            cmd = [
                'ffmpeg',
                '-i', video_path,
                '-vf', f'select={select_filter}',
                '-vsync', 'vfr',
                '-q:v', '2',
                '-y',
                os.path.join(temp_dir, 'preview_frame_%d.jpg')
            ]
            
            result = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace')
            
            existing_frame_paths = []
            for i in range(1, num_frames + 1):
                frame_path = os.path.join(temp_dir, f"preview_frame_{i}.jpg")
                if os.path.exists(frame_path):
                    existing_frame_paths.append(frame_path)
            
            if not existing_frame_paths:
                QMessageBox.warning(self, "警告", "未能抽取任何帧")
                return
            
            dialog.set_frames(video_path, timestamps, existing_frame_paths)
            
        except Exception as e:
            self.add_log(f"重新生成预览帧 - 错误: {str(e)}")
            QMessageBox.critical(self, "错误", f"重新生成失败: {str(e)}")

    def update_video_info(self, video_path, use_cache=True):
        try:
            if use_cache and video_path in self.video_info_cache:
                cached_info = self.video_info_cache[video_path]
                duration = cached_info['duration']
                total_frames = cached_info['total_frames']
                fps = cached_info['fps']
                md5_hash = cached_info.get('md5', '--')
                self.add_log(f"使用缓存的视频信息: {video_path}")
            else:
                cmd = [
                    'ffprobe',
                    '-v', 'quiet',
                    '-print_format', 'json',
                    '-show_streams',
                    video_path
                ]
                result = subprocess.run(cmd, capture_output=True, text=True, check=True, encoding='utf-8', errors='replace')
                info = json.loads(result.stdout)
                
                duration = 0
                total_frames = 0
                fps = 30.0
                
                for stream in info.get('streams', []):
                    if stream.get('codec_type') == 'video':
                        duration = float(stream.get('duration', 0))
                        if duration == 0:
                            duration = float(stream.get('duration_ts', 0)) / float(stream.get('time_base', '1/1').split('/')[1])
                        
                        r_frame_rate = stream.get('r_frame_rate', '30/1')
                        if '/' in r_frame_rate:
                            num, denom = r_frame_rate.split('/')
                            fps = float(num) / float(denom)
                            total_frames = int(duration * fps)
                        else:
                            fps = float(r_frame_rate)
                            total_frames = int(fps * duration)
                
                md5_hash = self.calculate_file_md5(video_path)
            
            self.video_info_cache[video_path] = {
                    'duration': duration,
                    'total_frames': total_frames,
                    'fps': fps,
                    'md5': md5_hash
                }
            
            self.duration_label.setText(f"视频时长: {duration:.2f}秒")
            self.total_frames_label.setText(f"总帧数: {total_frames}")
            self.fps_label.setText(f"帧率: {fps:.2f}fps")
            self.md5_label.setText(md5_hash)
            
            self.update_estimated_output_info(duration, total_frames, fps)
            
            self.current_video_info[video_path] = {
                'duration': duration,
                'total_frames': total_frames,
                'fps': fps,
                'md5': md5_hash
            }
            
        except Exception as e:
            self.add_log(f"获取视频信息失败: {str(e)}")

    def update_estimated_output_info(self, duration=None, total_frames=None, fps=None):
        if duration is None or total_frames is None or fps is None:
            if self.current_video_info:
                first_key = list(self.current_video_info.keys())[0]
                video_info = self.current_video_info[first_key]
                duration = video_info['duration']
                total_frames = video_info['total_frames']
                fps = video_info['fps']
            else:
                self.output_duration_label.setText("时长：--")
                self.output_total_frames_label.setText("总帧数：--")
                self.output_fps_label.setText("帧率：--")
                return
        
        current_duration = duration
        current_frames = total_frames
        
        if self.use_trim_checkbox.isChecked():
            trim_start = self.trim_start_spin.value()
            trim_end = self.trim_end_spin.value()
            
            if trim_end > duration:
                trim_end = int(duration)
            
            if trim_start < trim_end:
                current_duration = trim_end - trim_start
                current_frames = int(current_duration * fps)
        
        if self.use_extract_checkbox.isChecked():
            num_frames_to_extract = self.num_frames_spin.value()
            output_total_frames = max(0, current_frames - num_frames_to_extract)
        else:
            output_total_frames = current_frames
        
        output_duration = output_total_frames / fps if fps > 0 else current_duration
        
        self.output_duration_label.setText(f"时长：{output_duration:.2f}秒")
        self.output_total_frames_label.setText(f"总帧数：{output_total_frames}")
        self.output_fps_label.setText(f"帧率：{fps:.2f}fps")

    def add_log(self, message):
        if message == self.last_log_message:
            return
        self.last_log_message = message
        self.log_messages.append(message)
        
        if self.log_dialog and self.log_dialog.isVisible():
            self.log_dialog.log_text.append(message)
            self.log_dialog.log_text.verticalScrollBar().setValue(
                self.log_dialog.log_text.verticalScrollBar().maximum()
            )
    
    def show_log_dialog(self):
        if not self.log_dialog:
            self.log_dialog = LogDialog(self)
            self.log_dialog.setWindowTitle("日志输出")
            self.log_dialog.setGeometry(150, 150, 700, 500)
        
        self.log_dialog.log_text.clear()
        for msg in self.log_messages:
            self.log_dialog.log_text.append(msg)
        if self.log_messages:
            self.log_dialog.log_text.verticalScrollBar().setValue(
                self.log_dialog.log_text.verticalScrollBar().maximum()
            )
        
        self.log_dialog.show()
        self.log_dialog.activateWindow()
    
    def show_settings_dialog(self):
        dialog = SettingsDialog(self)
        if dialog.exec_() == QDialog.Accepted:
            self.apply_settings()
    
    def apply_settings(self):
        frame_count = self.settings_manager.get('default_frame_count')
        duration = self.settings_manager.get('default_duration')
        keep_audio = self.settings_manager.get('keep_audio')
        modify_md5 = self.settings_manager.get('modify_md5')
        
        if hasattr(self, 'num_frames_spin'):
            self.num_frames_spin.setValue(frame_count)
        if hasattr(self, 'end_time_spin'):
            self.end_time_spin.setValue(duration)
        if hasattr(self, 'keep_audio_check'):
            self.keep_audio_check.setChecked(keep_audio)
        if hasattr(self, 'modify_md5_check'):
            self.modify_md5_check.setChecked(modify_md5)
    
    def calculate_file_md5(self, file_path):
        try:
            import hashlib
            md5_hash = hashlib.md5()
            with open(file_path, 'rb') as f:
                for chunk in iter(lambda: f.read(4096), b""):
                    md5_hash.update(chunk)
            return md5_hash.hexdigest()
        except Exception as e:
            self.add_log(f"计算MD5失败: {str(e)}")
            return "计算失败"
    
    def _get_video_duration(self, video_path):
        if video_path in self.video_info_cache:
            return self.video_info_cache[video_path]['duration']
        
        try:
            cmd = [
                'ffprobe',
                '-v', 'quiet',
                '-print_format', 'json',
                '-show_streams',
                video_path
            ]
            result = subprocess.run(cmd, capture_output=True, text=True, check=True, encoding='utf-8', errors='replace')
            info = json.loads(result.stdout)
            
            for stream in info.get('streams', []):
                if stream.get('codec_type') == 'video':
                    duration = float(stream.get('duration', 0))
                    if duration == 0:
                        duration = float(stream.get('duration_ts', 0)) / float(stream.get('time_base', '1/1').split('/')[1])
                    return duration
        except Exception as e:
            self.add_log(f"获取视频时长失败: {str(e)}")
        
        return 0

    def start_extraction(self):
        num_frames = self.num_frames_spin.value()

        if self.batch_mode_btn.isChecked():
            if not self.selected_videos:
                QMessageBox.warning(self, "警告", "请添加要处理的视频文件")
                return

            output_dir = self.output_input.text()
            if not output_dir:
                QMessageBox.warning(self, "警告", "请选择输出目录")
                return

            if not os.path.exists(output_dir):
                try:
                    os.makedirs(output_dir)
                except PermissionError:
                    default_dir = os.path.join(os.path.expanduser("~"), "Documents", "VideoFrameExtractor")
                    if not os.path.exists(default_dir):
                        os.makedirs(default_dir)
                    
                    reply = QMessageBox.warning(
                        self, 
                        "权限不足", 
                        f"无法在当前位置创建目录：\n{output_dir}\n\n是否改为保存到默认目录？\n{default_dir}",
                        QMessageBox.Yes | QMessageBox.No,
                        QMessageBox.Yes
                    )
                    
                    if reply == QMessageBox.Yes:
                        output_dir = default_dir
                        self.output_input.setText(output_dir)
                        self.add_log(f"已改为保存到: {output_dir}")
                    else:
                        self.add_log("用户取消操作")
                        return
                except Exception as e:
                    QMessageBox.critical(self, "错误", f"创建输出目录失败: {str(e)}")
                    return
            
            try:
                test_file = os.path.join(output_dir, ".test_write.tmp")
                with open(test_file, 'w') as f:
                    f.write("test")
                os.remove(test_file)
            except Exception as e:
                default_dir = os.path.join(os.path.expanduser("~"), "Documents", "VideoFrameExtractor")
                if not os.path.exists(default_dir):
                    os.makedirs(default_dir)
                
                reply = QMessageBox.warning(
                    self, 
                    "写入失败", 
                    f"无法在当前位置写入文件：\n{output_dir}\n\n错误信息: {str(e)}\n\n是否改为保存到默认目录？\n{default_dir}",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.Yes
                )
                
                if reply == QMessageBox.Yes:
                    output_dir = default_dir
                    self.output_input.setText(output_dir)
                    self.add_log(f"已改为保存到: {output_dir}")
                else:
                    self.add_log("用户取消操作")
                    return

            self.log_messages.clear()
            self.last_log_message = ""
            self.progress_bar.setValue(0)
            self.status_label.setText("准备开始...")
            self.batch_status_label.setText("")
            self.start_btn.setEnabled(False)
            self.stop_btn.setEnabled(True)

            use_trim = self.use_trim_checkbox.isChecked()
            trim_start = self.trim_start_spin.value()
            trim_end = self.trim_end_spin.value()
            trim_mode = self.trim_mode_combo.currentData()
            
            self.worker_thread = WorkerThread(
                self.selected_videos, num_frames, output_dir, 
                is_batch=True, 
                use_trim=use_trim, 
                trim_start=trim_start, 
                trim_end=trim_end,
                trim_mode=trim_mode,
                modify_md5=self.modify_md5_checkbox.isChecked(),
                use_extract=self.use_extract_checkbox.isChecked(),
                keep_audio=self.keep_audio_checkbox.isChecked()
            )
            self.worker_thread.progress_updated.connect(self.update_progress)
            self.worker_thread.video_info_ready.connect(self.update_video_info_display)
            self.worker_thread.output_video_info.connect(self.update_output_video_info)
            self.worker_thread.task_completed.connect(self.on_task_completed)
            self.worker_thread.error_occurred.connect(self.on_error)
            self.worker_thread.batch_progress.connect(self.update_batch_progress)
            self.worker_thread.start()

        else:
            input_video = self.video_path_input.text()
            output_video = self.output_input.text()

            if not input_video:
                QMessageBox.warning(self, "警告", "请选择输入视频文件")
                return

            if not output_video:
                QMessageBox.warning(self, "警告", "请输入输出视频文件名")
                return

            if not os.path.exists(input_video):
                QMessageBox.warning(self, "警告", "输入视频文件不存在")
                return

            output_dir = os.path.dirname(output_video)
            if output_dir:
                try:
                    if not os.path.exists(output_dir):
                        os.makedirs(output_dir)
                except PermissionError:
                    default_dir = os.path.join(os.path.expanduser("~"), "Documents", "VideoFrameExtractor")
                    if not os.path.exists(default_dir):
                        os.makedirs(default_dir)
                    base_name = os.path.basename(output_video)
                    default_output = os.path.join(default_dir, base_name)
                    
                    reply = QMessageBox.warning(
                        self, 
                        "权限不足", 
                        f"无法在当前位置保存文件：\n{output_video}\n\n是否改为保存到默认目录？\n{default_output}",
                        QMessageBox.Yes | QMessageBox.No,
                        QMessageBox.Yes
                    )
                    
                    if reply == QMessageBox.Yes:
                        output_video = default_output
                        self.add_log(f"已改为保存到: {output_video}")
                    else:
                        self.add_log("用户取消操作")
                        return
                except Exception as e:
                    QMessageBox.critical(self, "错误", f"创建输出目录失败: {str(e)}")
                    return
            
            if output_dir:
                try:
                    test_file = os.path.join(output_dir, ".test_write.tmp")
                    with open(test_file, 'w') as f:
                        f.write("test")
                    os.remove(test_file)
                except Exception as e:
                    default_dir = os.path.join(os.path.expanduser("~"), "Documents", "VideoFrameExtractor")
                    if not os.path.exists(default_dir):
                        os.makedirs(default_dir)
                    base_name = os.path.basename(output_video)
                    default_output = os.path.join(default_dir, base_name)
                    
                    reply = QMessageBox.warning(
                        self, 
                        "写入失败", 
                        f"无法在当前位置写入文件：\n{output_video}\n\n错误信息: {str(e)}\n\n是否改为保存到默认目录？\n{default_output}",
                        QMessageBox.Yes | QMessageBox.No,
                        QMessageBox.Yes
                    )
                    
                    if reply == QMessageBox.Yes:
                        output_video = default_output
                        self.add_log(f"已改为保存到: {output_video}")
                    else:
                        self.add_log("用户取消操作")
                        return

            self.log_messages.clear()
            self.last_log_message = ""
            self.progress_bar.setValue(0)
            self.status_label.setText("准备开始...")
            self.batch_status_label.setText("")
            self.start_btn.setEnabled(False)
            self.stop_btn.setEnabled(True)

            use_trim = self.use_trim_checkbox.isChecked()
            trim_start = self.trim_start_spin.value()
            trim_end = self.trim_end_spin.value()
            trim_mode = self.trim_mode_combo.currentData()
            
            self.worker_thread = WorkerThread(
                input_video, num_frames, output_video,
                use_trim=use_trim,
                trim_start=trim_start,
                trim_end=trim_end,
                trim_mode=trim_mode,
                modify_md5=self.modify_md5_checkbox.isChecked(),
                use_extract=self.use_extract_checkbox.isChecked(),
                keep_audio=self.keep_audio_checkbox.isChecked()
            )
            self.worker_thread.progress_updated.connect(self.update_progress)
            self.worker_thread.video_info_ready.connect(self.update_video_info_display)
            self.worker_thread.output_video_info.connect(self.update_output_video_info)
            self.worker_thread.task_completed.connect(self.on_task_completed)
            self.worker_thread.error_occurred.connect(self.on_error)
            self.worker_thread.start()

    def stop_extraction(self):
        if self.worker_thread and self.worker_thread.isRunning():
            self.worker_thread.stop()
            self.status_label.setText("正在取消...")
            self.stop_btn.setEnabled(False)

    def update_progress(self, value, message):
        if value == -1:
            # 特殊情况：只记录日志，不更新进度条
            self.add_log(message)
        else:
            self.progress_bar.setValue(value)
            self.progress_percent_label.setText(f"{value}%")
            self.status_label.setText(message)
            self.add_log(message)

    def update_batch_progress(self, current, total, video_name):
        self.batch_status_label.setText(f"当前: [{current}/{total}] {video_name}")

    def update_video_info_display(self, duration, total_frames, fps=30.0):
        self.duration_label.setText(f"时长：{duration:.2f}秒")
        self.total_frames_label.setText(f"总帧数：{total_frames}")
        self.fps_label.setText(f"帧率：{fps:.2f}fps")
    
    def update_output_video_info(self, duration, total_frames, fps=30.0, md5="--"):
        self.output_duration_label.setText(f"时长：{duration:.2f}秒")
        self.output_total_frames_label.setText(f"总帧数：{total_frames}")
        self.output_fps_label.setText(f"帧率：{fps:.2f}fps")
        self.output_md5_label.setText(md5)

    def on_task_completed(self, success, message, output_path):
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.add_log(message)

        if success:
            self.current_output_path = output_path
            
            if self.batch_mode_btn.isChecked():
                QMessageBox.information(self, "批处理完成", f"{message}\n\n双击视频列表中的视频可以预览")
            else:
                QMessageBox.information(self, "完成", message)
        else:
            QMessageBox.warning(self, "失败", message)

    def on_error(self, message):
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)
        self.add_log(f"错误: {message}")
        QMessageBox.critical(self, "错误", message)

    def closeEvent(self, event):
        if self.worker_thread and self.worker_thread.isRunning():
            self.worker_thread.stop()
            self.worker_thread.wait()
        event.accept()

    def reset(self):
        self.video_path_input.clear()
        self.output_input.clear()
        self.selected_videos.clear()
        self.video_list.clear()
        self.update_video_count()
        
        self.duration_label.setText("视频时长: -")
        self.total_frames_label.setText("总帧数: -")
        self.fps_label.setText("帧率: -")
        self.md5_label.setText("--")
        self.output_duration_label.setText("视频时长: -")
        self.output_total_frames_label.setText("总帧数: -")
        self.output_fps_label.setText("帧率: -")
        self.output_md5_label.setText("--")
        
        self.progress_bar.setValue(0)
        self.status_label.setText("准备就绪")
        self.batch_status_label.setText("")
        self.log_messages.clear()
        
        self.current_output_path = None
        
        if self.worker_thread and self.worker_thread.isRunning():
            self.worker_thread.stop()
            self.worker_thread.wait()
        
        self.start_btn.setEnabled(True)
        self.stop_btn.setEnabled(False)

def log_error_to_file(message):
    import datetime
    log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
    os.makedirs(log_dir, exist_ok=True)
    log_file = os.path.join(log_dir, f"error_{datetime.datetime.now().strftime('%Y%m%d')}.log")
    with open(log_file, 'a', encoding='utf-8') as f:
        f.write(f"[{datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] {message}\n")

def ensure_log_dir():
    log_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logs")
    os.makedirs(log_dir, exist_ok=True)

if __name__ == '__main__':
    import sys
    import traceback
    
    ensure_log_dir()
    
    def excepthook(exc_type, exc_value, exc_traceback):
        error_msg = "".join(traceback.format_exception(exc_type, exc_value, exc_traceback))
        log_error_to_file(error_msg)
        print(f"程序崩溃，错误已记录到日志文件\n{error_msg}")
        sys.__excepthook__(exc_type, exc_value, exc_traceback)
    
    sys.excepthook = excepthook
    
    try:
        app = QApplication(sys.argv)
        window = VideoFrameExtractorGUI()
        window.show()
        sys.exit(app.exec_())
    except Exception as e:
        error_trace = traceback.format_exc()
        log_error_to_file(error_trace)
        print(f"程序启动失败: {str(e)}\n{error_trace}")
        sys.exit(1)