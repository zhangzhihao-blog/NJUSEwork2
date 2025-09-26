#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import sys
import os
import json
import random
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
    QLabel, QPushButton, QFileDialog, QListWidget, QListWidgetItem, 
    QSplitter, QGroupBox, QGridLayout, QSpinBox, QComboBox, QSlider, 
    QColorDialog, QTabWidget, QLineEdit, QCheckBox, QDoubleSpinBox,
    QMessageBox, QMenu, QAction, QInputDialog
)
from PyQt5.QtGui import (
    QPixmap, QImage, QPainter, QColor, QFont, QFontDatabase, 
    QIcon, QCursor, QFontMetrics
)
from PyQt5.QtCore import Qt, QPoint, QRect, QSize


class WatermarkApp(QMainWindow):
    def __init__(self):
        super().__init__()
        
        # 应用状态
        self.images = []  # 存储图片路径和QPixmap对象
        self.current_image_index = -1
        self.watermark_text = "水印文字"
        self.watermark_position = QPoint(100, 100)  # 默认水印位置
        self.watermark_color = QColor(255, 255, 255)  # 白色
        self.watermark_opacity = 128  # 半透明
        self.watermark_font = QFont("SimHei", 24)  # 默认字体
        self.watermark_size = 24  # 字体大小
        self.watermark_rotation = 0  # 旋转角度
        self.watermark_is_bold = False
        self.watermark_is_italic = False
        self.is_dragging = False
        self.drag_start = QPoint()
        self.output_format = "PNG"
        self.output_folder = ""
        self.output_prefix = ""
        self.output_suffix = "_watermarked"
        self.export_quality = 95
        
        # 定义特殊常量表示预设位置
        self.RIGHT_POS = -1
        self.CENTER_POS = -2
        self.BOTTOM_POS = -3
        
        # 预设位置
        self.preset_positions = {
            "左上角": QPoint(20, 50),  # 增加上边距
            "右上角": QPoint(self.RIGHT_POS, 50),  # 增加上边距
            "左下角": QPoint(20, self.BOTTOM_POS),
            "右下角": QPoint(self.RIGHT_POS, self.BOTTOM_POS),
            "中心": QPoint(self.CENTER_POS, self.CENTER_POS)
        }
        
        # 模板管理
        self.templates = {}
        self.template_file = os.path.join(os.path.expanduser("~"), ".watermark_app_templates.json")
        self.load_templates()
        
        # 初始化UI
        self.init_ui()
        
        # 设置窗口属性
        self.setWindowTitle("图片水印工具")
        self.resize(1000, 700)
    
    def init_ui(self):
        # 创建中心部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 主布局
        main_layout = QVBoxLayout(central_widget)
        
        # 创建顶部工具栏
        toolbar_layout = QHBoxLayout()
        
        # 导入按钮
        import_btn = QPushButton("导入图片")
        import_btn.clicked.connect(self.import_images)
        toolbar_layout.addWidget(import_btn)
        
        # 导入文件夹按钮
        import_folder_btn = QPushButton("导入文件夹")
        import_folder_btn.clicked.connect(self.import_folder)
        toolbar_layout.addWidget(import_folder_btn)
        
        # 导出按钮
        export_btn = QPushButton("导出图片")
        export_btn.clicked.connect(self.export_images)
        toolbar_layout.addWidget(export_btn)
        
        # 模板按钮
        template_btn = QPushButton("水印模板")
        template_btn.setMenu(self.create_template_menu())
        toolbar_layout.addWidget(template_btn)
        
        toolbar_layout.addStretch()
        
        main_layout.addLayout(toolbar_layout)
        
        # 创建分割器
        splitter = QSplitter(Qt.Horizontal)
        
        # 左侧图片列表
        self.image_list_widget = QListWidget()
        self.image_list_widget.setViewMode(QListWidget.IconMode)
        self.image_list_widget.setIconSize(QSize(120, 90))
        self.image_list_widget.setResizeMode(QListWidget.Adjust)
        self.image_list_widget.itemClicked.connect(self.on_image_selected)
        splitter.addWidget(self.image_list_widget)
        
        # 右侧预览和设置
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        
        # 预览区域
        self.preview_label = QLabel("预览区域")
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setMinimumSize(400, 300)
        self.preview_label.setStyleSheet("background-color: #f0f0f0;")
        self.preview_label.mousePressEvent = self.on_preview_mouse_press
        self.preview_label.mouseMoveEvent = self.on_preview_mouse_move
        self.preview_label.mouseReleaseEvent = self.on_preview_mouse_release
        right_layout.addWidget(self.preview_label)
        
        # 设置面板
        settings_tab = QTabWidget()
        
        # 文本水印设置
        text_settings = QWidget()
        text_layout = QVBoxLayout(text_settings)
        
        # 水印文本设置
        text_group = QGroupBox("水印文本")
        text_group_layout = QVBoxLayout(text_group)
        
        self.text_edit = QLineEdit(self.watermark_text)
        self.text_edit.textChanged.connect(self.on_text_changed)
        text_group_layout.addWidget(self.text_edit)
        
        text_layout.addWidget(text_group)
        
        # 字体设置
        font_group = QGroupBox("字体设置")
        font_group_layout = QGridLayout(font_group)
        
        font_group_layout.addWidget(QLabel("字体大小:"), 0, 0)
        self.font_size_spin = QSpinBox()
        self.font_size_spin.setRange(8, 100)
        self.font_size_spin.setValue(self.watermark_size)
        self.font_size_spin.valueChanged.connect(self.on_font_size_changed)
        font_group_layout.addWidget(self.font_size_spin, 0, 1)
        
        font_group_layout.addWidget(QLabel("透明度:"), 1, 0)
        self.opacity_slider = QSlider(Qt.Horizontal)
        self.opacity_slider.setRange(0, 255)
        self.opacity_slider.setValue(self.watermark_opacity)
        self.opacity_slider.valueChanged.connect(self.on_opacity_changed)
        font_group_layout.addWidget(self.opacity_slider, 1, 1)
        
        self.opacity_label = QLabel(f"{int(self.watermark_opacity / 255 * 100)}%")
        font_group_layout.addWidget(self.opacity_label, 1, 2)
        
        # 字体样式
        style_layout = QHBoxLayout()
        self.bold_check = QCheckBox("粗体")
        self.bold_check.stateChanged.connect(self.on_font_style_changed)
        self.italic_check = QCheckBox("斜体")
        self.italic_check.stateChanged.connect(self.on_font_style_changed)
        style_layout.addWidget(self.bold_check)
        style_layout.addWidget(self.italic_check)
        style_layout.addStretch()
        font_group_layout.addLayout(style_layout, 2, 0, 1, 3)
        
        text_layout.addWidget(font_group)
        
        # 颜色设置
        color_group = QGroupBox("颜色设置")
        color_group_layout = QHBoxLayout(color_group)
        
        self.color_button = QPushButton("选择颜色")
        self.color_button.setStyleSheet(f"background-color: {self.watermark_color.name()};")
        self.color_button.clicked.connect(self.on_color_select)
        color_group_layout.addWidget(self.color_button)
        
        text_layout.addWidget(color_group)
        
        # 位置设置
        position_group = QGroupBox("位置设置")
        position_group_layout = QGridLayout(position_group)
        
        row = 0
        col = 0
        for pos_name in self.preset_positions.keys():
            btn = QPushButton(pos_name)
            btn.clicked.connect(lambda checked, pos=pos_name: self.set_preset_position(pos))
            position_group_layout.addWidget(btn, row, col)
            col += 1
            if col > 2:
                col = 0
                row += 1
        
        text_layout.addWidget(position_group)
        
        # 旋转设置
        rotation_group = QGroupBox("旋转设置")
        rotation_group_layout = QHBoxLayout(rotation_group)
        
        rotation_group_layout.addWidget(QLabel("角度:"))
        self.rotation_spin = QDoubleSpinBox()
        self.rotation_spin.setRange(-180, 180)
        self.rotation_spin.setValue(self.watermark_rotation)
        self.rotation_spin.setSingleStep(15)
        self.rotation_spin.valueChanged.connect(self.on_rotation_changed)
        rotation_group_layout.addWidget(self.rotation_spin)
        
        text_layout.addWidget(rotation_group)
        
        text_layout.addStretch()
        
        settings_tab.addTab(text_settings, "文本水印")
        
        # 导出设置
        export_settings = QWidget()
        export_layout = QVBoxLayout(export_settings)
        
        # 输出文件夹
        folder_group = QHBoxLayout()
        folder_group.addWidget(QLabel("输出文件夹:"))
        self.output_folder_edit = QLineEdit(self.output_folder)
        folder_group.addWidget(self.output_folder_edit)
        select_folder_btn = QPushButton("浏览...")
        select_folder_btn.clicked.connect(self.select_output_folder)
        folder_group.addWidget(select_folder_btn)
        export_layout.addLayout(folder_group)
        
        # 输出格式
        format_group = QHBoxLayout()
        format_group.addWidget(QLabel("输出格式:"))
        self.format_combo = QComboBox()
        self.format_combo.addItems(["PNG", "JPEG"])
        self.format_combo.setCurrentText(self.output_format)
        self.format_combo.currentTextChanged.connect(self.on_format_changed)
        format_group.addWidget(self.format_combo)
        export_layout.addLayout(format_group)
        
        # 文件名设置
        name_group = QGroupBox("文件名设置")
        name_group_layout = QGridLayout(name_group)
        
        name_group_layout.addWidget(QLabel("前缀:"), 0, 0)
        self.prefix_edit = QLineEdit(self.output_prefix)
        self.prefix_edit.textChanged.connect(self.on_prefix_changed)
        name_group_layout.addWidget(self.prefix_edit, 0, 1)
        
        name_group_layout.addWidget(QLabel("后缀:"), 1, 0)
        self.suffix_edit = QLineEdit(self.output_suffix)
        self.suffix_edit.textChanged.connect(self.on_suffix_changed)
        name_group_layout.addWidget(self.suffix_edit, 1, 1)
        
        export_layout.addWidget(name_group)
        
        # 图片质量
        quality_group = QHBoxLayout()
        quality_group.addWidget(QLabel("图片质量:"))
        self.quality_slider = QSlider(Qt.Horizontal)
        self.quality_slider.setRange(1, 100)
        self.quality_slider.setValue(self.export_quality)
        self.quality_slider.valueChanged.connect(self.on_quality_changed)
        quality_group.addWidget(self.quality_slider)
        
        self.quality_label = QLabel(f"{self.export_quality}%")
        quality_group.addWidget(self.quality_label)
        export_layout.addLayout(quality_group)
        
        export_layout.addStretch()
        
        settings_tab.addTab(export_settings, "导出设置")
        
        right_layout.addWidget(settings_tab)
        
        splitter.addWidget(right_panel)
        splitter.setSizes([200, 800])  # 设置初始大小比例
        
        main_layout.addWidget(splitter)
        
        # 状态栏
        self.statusBar().showMessage("就绪")
    
    def create_template_menu(self):
        menu = QMenu()
        
        save_action = QAction("保存当前设置为模板", self)
        save_action.triggered.connect(self.save_template)
        menu.addAction(save_action)
        
        menu.addSeparator()
        
        # 添加已保存的模板
        if self.templates:
            for name in self.templates.keys():
                action = QAction(name, self)
                action.triggered.connect(lambda checked, n=name: self.load_template(n))
                menu.addAction(action)
        else:
            no_template_action = QAction("无已保存模板", self)
            no_template_action.setEnabled(False)
            menu.addAction(no_template_action)
        
        menu.addSeparator()
        
        manage_action = QAction("管理模板", self)
        manage_action.triggered.connect(self.manage_templates)
        menu.addAction(manage_action)
        
        return menu
    
    def import_images(self):
        # 支持选择多个文件
        file_paths, _ = QFileDialog.getOpenFileNames(
            self, "选择图片文件", "", 
            "图片文件 (*.jpg *.jpeg *.png *.bmp *.tiff *.tif)"
        )
        
        if file_paths:
            self.add_images(file_paths)
    
    def import_folder(self):
        folder_path = QFileDialog.getExistingDirectory(self, "选择文件夹", "")
        
        if folder_path:
            # 获取文件夹中的所有图片文件
            image_extensions = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif']
            file_paths = []
            
            for file in os.listdir(folder_path):
                ext = os.path.splitext(file)[1].lower()
                if ext in image_extensions:
                    file_paths.append(os.path.join(folder_path, file))
            
            if file_paths:
                self.add_images(file_paths)
            else:
                QMessageBox.information(self, "提示", "所选文件夹中没有找到支持的图片文件")
    
    def add_images(self, file_paths):
        for file_path in file_paths:
            # 检查文件是否已经添加
            already_added = False
            for image_info in self.images:
                if image_info["path"] == file_path:
                    already_added = True
                    break
            
            if not already_added:
                # 创建列表项
                item = QListWidgetItem(os.path.basename(file_path))
                
                # 加载图片并创建缩略图
                pixmap = QPixmap(file_path)
                if not pixmap.isNull():
                    # 保存图片信息
                    self.images.append({
                        "path": file_path,
                        "pixmap": pixmap
                    })
                    
                    # 设置缩略图
                    thumbnail = pixmap.scaled(
                        120, 90, Qt.KeepAspectRatio, Qt.SmoothTransformation
                    )
                    item.setIcon(QIcon(thumbnail))
                    
                    # 添加到列表
                    self.image_list_widget.addItem(item)
        
        # 如果这是第一次添加图片，自动选中第一张
        if self.image_list_widget.count() > 0 and self.current_image_index == -1:
            self.image_list_widget.setCurrentRow(0)
            self.on_image_selected(self.image_list_widget.currentItem())
        
        self.statusBar().showMessage(f"已加载 {len(file_paths)} 张图片")
    
    def on_image_selected(self, item):
        if item:
            # 获取选中图片的索引
            self.current_image_index = self.image_list_widget.row(item)
            
            # 显示预览
            self.update_preview()
    
    def update_preview(self):
        if 0 <= self.current_image_index < len(self.images):
            # 获取当前图片
            current_image = self.images[self.current_image_index]
            pixmap = current_image["pixmap"].copy()
            
            # 创建可绘制的副本
            painter = QPainter(pixmap)
            painter.setOpacity(self.watermark_opacity / 255.0)
            painter.setPen(self.watermark_color)
            
            # 设置字体
            font = self.watermark_font
            font.setPointSize(self.watermark_size)
            font.setBold(self.watermark_is_bold)
            font.setItalic(self.watermark_is_italic)
            painter.setFont(font)
            
            # 计算实际位置
            actual_position = self.calculate_actual_position(pixmap.size())
            
            # 应用旋转
            if self.watermark_rotation != 0:
                painter.save()
                painter.translate(actual_position.x(), actual_position.y())
                painter.rotate(self.watermark_rotation)
                painter.drawText(0, 0, self.watermark_text)
                painter.restore()
            else:
                painter.drawText(actual_position, self.watermark_text)
            
            painter.end()
            
            # 缩放图片以适应预览区域
            scaled_pixmap = pixmap.scaled(
                self.preview_label.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            
            self.preview_label.setPixmap(scaled_pixmap)
    
    def calculate_actual_position(self, image_size):
        pos = self.watermark_position
        
        # 处理预设位置
        if pos.x() == self.RIGHT_POS:
            # 对于右侧位置，计算文本宽度并调整位置
            # 以便文本结束于右侧边缘
            font = self.watermark_font
            font.setPointSize(self.watermark_size)
            font.setBold(self.watermark_is_bold)
            font.setItalic(self.watermark_is_italic)
            
            # 创建一个临时的QFontMetrics来计算文本宽度
            font_metrics = QFontMetrics(font)
            text_width = font_metrics.width(self.watermark_text)
            
            x = image_size.width() - 20 - text_width
        elif pos.x() == self.CENTER_POS:
            x = image_size.width() // 2
        else:
            x = pos.x()
            
        if pos.y() == self.BOTTOM_POS:
            y = image_size.height() - 20
        elif pos.y() == self.CENTER_POS:
            y = image_size.height() // 2
        else:
            y = pos.y()
            
        return QPoint(x, y)
    
    def on_text_changed(self, text):
        self.watermark_text = text
        self.update_preview()
    
    def on_font_size_changed(self, size):
        self.watermark_size = size
        self.update_preview()
    
    def on_opacity_changed(self, opacity):
        self.watermark_opacity = opacity
        self.opacity_label.setText(f"{int(opacity / 255 * 100)}%")
        self.update_preview()
    
    def on_font_style_changed(self):
        self.watermark_is_bold = self.bold_check.isChecked()
        self.watermark_is_italic = self.italic_check.isChecked()
        self.update_preview()
    
    def on_color_select(self):
        color = QColorDialog.getColor(self.watermark_color, self, "选择水印颜色")
        if color.isValid():
            self.watermark_color = color
            self.color_button.setStyleSheet(f"background-color: {color.name()};")
            self.update_preview()
    
    def set_preset_position(self, position_name):
        if position_name in self.preset_positions:
            self.watermark_position = self.preset_positions[position_name]
            self.update_preview()
    
    def on_rotation_changed(self, rotation):
        self.watermark_rotation = rotation
        self.update_preview()
    
    def on_preview_mouse_press(self, event):
        if event.button() == Qt.LeftButton and self.current_image_index != -1:
            self.is_dragging = True
            self.drag_start = event.pos()
            QApplication.setOverrideCursor(QCursor(Qt.ClosedHandCursor))
    
    def on_preview_mouse_move(self, event):
        if self.is_dragging:
            # 计算鼠标移动的距离
            delta = event.pos() - self.drag_start
            
            # 确保位置是具体的坐标而不是预设位置
            if (self.watermark_position.x() == self.RIGHT_POS or 
                self.watermark_position.x() == self.CENTER_POS or 
                self.watermark_position.y() == self.BOTTOM_POS or 
                self.watermark_position.y() == self.CENTER_POS):
                # 如果是预设位置，转换为具体坐标
                current_image = self.images[self.current_image_index]
                actual_pos = self.calculate_actual_position(current_image["pixmap"].size())
                self.watermark_position = actual_pos
            
            # 更新水印位置
            self.watermark_position += delta
            
            # 更新拖动起始点
            self.drag_start = event.pos()
            
            # 更新预览
            self.update_preview()
    
    def on_preview_mouse_release(self, event):
        if event.button() == Qt.LeftButton and self.is_dragging:
            self.is_dragging = False
            QApplication.restoreOverrideCursor()
    
    def select_output_folder(self):
        folder_path = QFileDialog.getExistingDirectory(self, "选择输出文件夹", self.output_folder)
        if folder_path:
            self.output_folder = folder_path
            self.output_folder_edit.setText(folder_path)
    
    def on_format_changed(self, format):
        self.output_format = format
    
    def on_prefix_changed(self, prefix):
        self.output_prefix = prefix
    
    def on_suffix_changed(self, suffix):
        self.output_suffix = suffix
    
    def on_quality_changed(self, quality):
        self.export_quality = quality
        self.quality_label.setText(f"{quality}%")
    
    def export_images(self):
        # 检查是否有图片可以导出
        if not self.images:
            QMessageBox.warning(self, "警告", "没有图片可以导出")
            return
        
        # 检查是否设置了输出文件夹
        if not self.output_folder:
            # 提示用户选择输出文件夹
            self.select_output_folder()
            if not self.output_folder:
                return
        
        # 确保输出文件夹存在
        os.makedirs(self.output_folder, exist_ok=True)
        
        # 处理每张图片
        success_count = 0
        
        for image_info in self.images:
            try:
                # 获取原始图片
                pixmap = image_info["pixmap"].copy()
                
                # 创建可绘制的副本
                painter = QPainter(pixmap)
                painter.setOpacity(self.watermark_opacity / 255.0)
                painter.setPen(self.watermark_color)
                
                # 设置字体
                font = self.watermark_font
                font.setPointSize(self.watermark_size)
                font.setBold(self.watermark_is_bold)
                font.setItalic(self.watermark_is_italic)
                painter.setFont(font)
                
                # 计算实际位置
                actual_position = self.calculate_actual_position(pixmap.size())
                
                # 应用旋转
                if self.watermark_rotation != 0:
                    painter.save()
                    painter.translate(actual_position.x(), actual_position.y())
                    painter.rotate(self.watermark_rotation)
                    painter.drawText(0, 0, self.watermark_text)
                    painter.restore()
                else:
                    painter.drawText(actual_position, self.watermark_text)
                
                painter.end()
                
                # 构建输出文件名
                base_name = os.path.basename(image_info["path"])
                name_without_ext = os.path.splitext(base_name)[0]
                ext = ".png" if self.output_format == "PNG" else ".jpg"
                output_file_name = f"{self.output_prefix}{name_without_ext}{self.output_suffix}{ext}"
                output_path = os.path.join(self.output_folder, output_file_name)
                
                # 保存图片
                if self.output_format == "PNG":
                    pixmap.save(output_path, "PNG")
                else:
                    pixmap.save(output_path, "JPEG", quality=self.export_quality)
                
                success_count += 1
            except Exception as e:
                print(f"导出图片时出错: {e}")
        
        # 显示导出结果
        if success_count > 0:
            QMessageBox.information(self, "成功", f"成功导出 {success_count} 张图片到 {self.output_folder}")
        else:
            QMessageBox.warning(self, "失败", "导出图片失败")
    
    def save_template(self):
        # 获取模板名称
        name, ok = QInputDialog.getText(self, "保存模板", "请输入模板名称:")
        if ok and name:
            # 保存当前设置
            self.templates[name] = {
                "text": self.watermark_text,
                "position": {
                    "x": self.watermark_position.x(),
                    "y": self.watermark_position.y()
                },
                "color": self.watermark_color.name(),
                "opacity": self.watermark_opacity,
                "font_size": self.watermark_size,
                "is_bold": self.watermark_is_bold,
                "is_italic": self.watermark_is_italic,
                "rotation": self.watermark_rotation
            }
            
            # 保存到文件
            self.save_templates()
            
            QMessageBox.information(self, "成功", f"模板 '{name}' 已保存")
    
    def load_template(self, name):
        if name in self.templates:
            template = self.templates[name]
            
            # 应用模板设置
            self.watermark_text = template["text"]
            self.text_edit.setText(self.watermark_text)
            
            pos = template["position"]
            self.watermark_position = QPoint(pos["x"], pos["y"])
            
            self.watermark_color = QColor(template["color"])
            self.color_button.setStyleSheet(f"background-color: {self.watermark_color.name()};")
            
            self.watermark_opacity = template["opacity"]
            self.opacity_slider.setValue(self.watermark_opacity)
            self.opacity_label.setText(f"{int(self.watermark_opacity / 255 * 100)}%")
            
            self.watermark_size = template["font_size"]
            self.font_size_spin.setValue(self.watermark_size)
            
            self.watermark_is_bold = template["is_bold"]
            self.bold_check.setChecked(self.watermark_is_bold)
            
            self.watermark_is_italic = template["is_italic"]
            self.italic_check.setChecked(self.watermark_is_italic)
            
            self.watermark_rotation = template["rotation"]
            self.rotation_spin.setValue(self.watermark_rotation)
            
            # 更新预览
            self.update_preview()
    
    def manage_templates(self):
        # 创建一个简单的对话框来管理模板
        template_names = list(self.templates.keys())
        
        if not template_names:
            QMessageBox.information(self, "管理模板", "没有已保存的模板")
            return
        
        # 让用户选择要删除的模板
        name, ok = QInputDialog.getItem(
            self, "管理模板", "选择要删除的模板:", 
            template_names, 0, False
        )
        
        if ok and name:
            # 删除模板
            del self.templates[name]
            
            # 保存更改
            self.save_templates()
            
            QMessageBox.information(self, "成功", f"模板 '{name}' 已删除")
    
    def save_templates(self):
        try:
            with open(self.template_file, "w") as f:
                json.dump(self.templates, f)
        except Exception as e:
            print(f"保存模板时出错: {e}")
    
    def load_templates(self):
        try:
            if os.path.exists(self.template_file):
                with open(self.template_file, "r") as f:
                    self.templates = json.load(f)
        except Exception as e:
            print(f"加载模板时出错: {e}")
            self.templates = {}
    
    def resizeEvent(self, event):
        # 窗口大小改变时更新预览
        super().resizeEvent(event)
        self.update_preview()


if __name__ == "__main__":
    # 确保中文显示正常
    import sys
    
    # 创建应用程序
    app = QApplication(sys.argv)
    
    # 设置应用程序样式
    app.setStyle("Fusion")
    
    # 创建主窗口
    window = WatermarkApp()
    window.show()
    
    # 运行应用程序
    sys.exit(app.exec_())