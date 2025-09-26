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
        
        # 默认水印设置（用于新图片）
        self.default_watermark_text = "水印文字"
        self.default_watermark_position = QPoint(100, 100)  # 默认水印位置
        self.default_watermark_color = QColor(255, 255, 255)  # 白色
        self.default_watermark_opacity = 128  # 半透明
        self.default_watermark_size = 24  # 字体大小
        self.default_watermark_rotation = 0  # 旋转角度
        self.default_watermark_is_bold = False
        self.default_watermark_is_italic = False
        
        # 当前水印设置（指向当前图片的水印设置）
        self.watermark_text = self.default_watermark_text
        self.watermark_position = self.default_watermark_position
        self.watermark_color = self.default_watermark_color
        self.watermark_opacity = self.default_watermark_opacity
        self.watermark_size = self.default_watermark_size
        self.watermark_rotation = self.default_watermark_rotation
        self.watermark_is_bold = self.default_watermark_is_bold
        self.watermark_is_italic = self.default_watermark_is_italic
        
        self.watermark_font = QFont("SimHei", 24)  # 默认字体
        self.is_dragging = False
        self.drag_start = QPoint()
        self.output_format = "PNG"
        self.output_folder = ""
        self.output_prefix = ""
        self.output_suffix = "_watermarked"
        self.export_quality = 95
        self.prevent_overwrite = True  # 默认防止覆盖原图
        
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
        
        # 左侧图片列表 - 启用拖拽功能
        self.image_list_widget = QListWidget()
        self.image_list_widget.setViewMode(QListWidget.IconMode)
        self.image_list_widget.setIconSize(QSize(120, 90))
        self.image_list_widget.setResizeMode(QListWidget.Adjust)
        self.image_list_widget.itemClicked.connect(self.on_image_selected)
        # 启用拖拽功能
        self.image_list_widget.setDragEnabled(True)
        self.image_list_widget.setAcceptDrops(True)
        self.image_list_widget.setDropIndicatorShown(True)
        self.image_list_widget.setDragDropMode(QListWidget.DragDrop)
        
        # 设置统一的网格大小，确保图片位置上下对齐
        self.image_list_widget.setGridSize(QSize(140, 120))  # 宽度140，高度120（包含图片和文本）
        self.image_list_widget.setWordWrap(True)  # 允许文本换行
        self.image_list_widget.setTextElideMode(Qt.ElideRight)  # 文本过长时显示省略号
        
        splitter.addWidget(self.image_list_widget)
        
        # 右侧预览和设置
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        
        # 预览区域 - 启用拖拽功能
        self.preview_label = QLabel("预览区域")
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setMinimumSize(400, 300)
        self.preview_label.setStyleSheet("background-color: #f0f0f0;")
        self.preview_label.mousePressEvent = self.on_preview_mouse_press
        self.preview_label.mouseMoveEvent = self.on_preview_mouse_move
        self.preview_label.mouseReleaseEvent = self.on_preview_mouse_release
        # 启用拖拽功能
        self.preview_label.setAcceptDrops(True)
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
        
        # 输出文件夹 - 添加防止覆盖原图的检查
        folder_group = QHBoxLayout()
        folder_group.addWidget(QLabel("输出文件夹:"))
        self.output_folder_edit = QLineEdit(self.output_folder)
        folder_group.addWidget(self.output_folder_edit)
        select_folder_btn = QPushButton("浏览...")
        select_folder_btn.clicked.connect(self.select_output_folder)
        folder_group.addWidget(select_folder_btn)
        export_layout.addLayout(folder_group)
        
        # 添加防止覆盖原图的检查框
        self.prevent_overwrite_check = QCheckBox("防止覆盖原图（禁止导出到原文件夹）")
        self.prevent_overwrite_check.setChecked(True)  # 默认选中
        self.prevent_overwrite_check.stateChanged.connect(self.on_prevent_overwrite_changed)
        export_layout.addWidget(self.prevent_overwrite_check)
        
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
        
        # 连接实时预览信号
        self.connect_preview_signals()
        
        # 启用拖拽事件
        self.setAcceptDrops(True)
        
    def connect_preview_signals(self):
        """连接所有需要实时预览的信号"""
        # 文本变化
        self.text_edit.textChanged.connect(self.update_preview)
        
        # 字体大小变化
        self.font_size_spin.valueChanged.connect(self.update_preview)
        
        # 透明度变化
        self.opacity_slider.valueChanged.connect(self.update_preview)
        
        # 字体样式变化
        self.bold_check.stateChanged.connect(self.update_preview)
        self.italic_check.stateChanged.connect(self.update_preview)
        
        # 旋转角度变化
        self.rotation_spin.valueChanged.connect(self.update_preview)
        
        # 输出格式变化
        self.format_combo.currentTextChanged.connect(self.update_preview)
        
        # 质量变化
        self.quality_slider.valueChanged.connect(self.update_preview)

    def on_prevent_overwrite_changed(self, state):
        """防止覆盖原图设置变化"""
        if state == Qt.Checked:
            self.prevent_overwrite = True
        else:
            self.prevent_overwrite = False
    
    def dragEnterEvent(self, event):
        """处理拖拽进入事件"""
        if event.mimeData().hasUrls():
            event.acceptProposedAction()
        else:
            event.ignore()
    
    def dropEvent(self, event):
        """处理拖拽放置事件"""
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            file_paths = []
            
            for url in urls:
                # 获取本地文件路径
                file_path = url.toLocalFile()
                if os.path.isfile(file_path):
                    # 检查是否为图片文件
                    image_extensions = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif']
                    ext = os.path.splitext(file_path)[1].lower()
                    if ext in image_extensions:
                        file_paths.append(file_path)
            
            if file_paths:
                self.add_images(file_paths)
                event.acceptProposedAction()
            else:
                event.ignore()
        else:
            event.ignore()
    
    def import_images(self):
        """导入图片文件"""
        # 支持选择多个文件
        file_paths, _ = QFileDialog.getOpenFileNames(
            self, "选择图片文件", "", 
            "图片文件 (*.jpg *.jpeg *.png *.bmp *.tiff *.tif)"
        )
        
        if file_paths:
            self.add_images(file_paths)
    
    def import_folder(self):
        """导入文件夹中的所有图片"""
        folder_path = QFileDialog.getExistingDirectory(self, "选择文件夹", "")
        
        if folder_path:
            # 获取文件夹中的所有图片文件
            image_extensions = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.tif']
            file_paths = []
            
            try:
                for file in os.listdir(folder_path):
                    file_path = os.path.join(folder_path, file)
                    if os.path.isfile(file_path):  # 确保是文件而不是文件夹
                        ext = os.path.splitext(file)[1].lower()
                        if ext in image_extensions:
                            file_paths.append(file_path)
                
                if file_paths:
                    self.add_images(file_paths)
                else:
                    QMessageBox.information(self, "提示", "所选文件夹中没有找到支持的图片文件")
            except Exception as e:
                QMessageBox.warning(self, "错误", f"导入文件夹时出错: {str(e)}")
    
    def add_images(self, file_paths):
        """添加图片到列表"""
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
                    # 如果默认位置是预设位置，计算实际坐标
                    initial_position = QPoint(self.default_watermark_position)
                    
                    # 检查是否是预设位置
                    if (initial_position.x() == self.RIGHT_POS or 
                        initial_position.x() == self.CENTER_POS or
                        initial_position.y() == self.BOTTOM_POS or
                        initial_position.y() == self.CENTER_POS):
                        
                        # 计算实际位置
                        actual_position = self.calculate_actual_position(pixmap.size())
                        initial_position = actual_position
                    
                    # 为每张图片创建独立的水印设置
                    watermark_settings = {
                        "text": self.default_watermark_text,
                        "position": QPoint(initial_position),  # 保存实际坐标，不是预设位置常量
                        "color": QColor(self.default_watermark_color),
                        "opacity": self.default_watermark_opacity,
                        "size": self.default_watermark_size,
                        "rotation": self.default_watermark_rotation,
                        "is_bold": self.default_watermark_is_bold,
                        "is_italic": self.default_watermark_is_italic
                    }
                    
                    # 保存图片信息（包含独立的水印设置）
                    self.images.append({
                        "path": file_path,
                        "pixmap": pixmap,
                        "watermark": watermark_settings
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
    
    def on_text_changed(self, text):
        """水印文本变化"""
        self.watermark_text = text
        # 更新当前图片的水印设置
        if 0 <= self.current_image_index < len(self.images):
            self.images[self.current_image_index]["watermark"]["text"] = text
        self.update_preview()
    
    def on_font_size_changed(self, size):
        """字体大小变化"""
        self.watermark_size = size
        # 更新当前图片的水印设置
        if 0 <= self.current_image_index < len(self.images):
            self.images[self.current_image_index]["watermark"]["size"] = size
        self.update_preview()
    
    def on_opacity_changed(self, opacity):
        """透明度变化"""
        self.watermark_opacity = opacity
        self.opacity_label.setText(f"{int(opacity / 255 * 100)}%")
        # 更新当前图片的水印设置
        if 0 <= self.current_image_index < len(self.images):
            self.images[self.current_image_index]["watermark"]["opacity"] = opacity
        self.update_preview()
    
    def on_font_style_changed(self):
        """字体样式变化"""
        self.watermark_is_bold = self.bold_check.isChecked()
        self.watermark_is_italic = self.italic_check.isChecked()
        # 更新当前图片的水印设置
        if 0 <= self.current_image_index < len(self.images):
            self.images[self.current_image_index]["watermark"]["is_bold"] = self.watermark_is_bold
            self.images[self.current_image_index]["watermark"]["is_italic"] = self.watermark_is_italic
        self.update_preview()
    
    def on_color_select(self):
        """选择颜色"""
        color = QColorDialog.getColor(self.watermark_color, self, "选择水印颜色")
        if color.isValid():
            self.watermark_color = color
            self.color_button.setStyleSheet(f"background-color: {color.name()};")
            # 更新当前图片的水印设置
            if 0 <= self.current_image_index < len(self.images):
                self.images[self.current_image_index]["watermark"]["color"] = color
            self.update_preview()
    
    def set_preset_position(self, position_name):
        """设置预设位置"""
        if position_name in self.preset_positions:
            # 获取预设位置的特殊坐标
            preset_position = self.preset_positions[position_name]
            
            # 设置预设位置
            self.watermark_position = QPoint(preset_position)
            
            # 计算实际位置
            if 0 <= self.current_image_index < len(self.images):
                current_image = self.images[self.current_image_index]
                pixmap = current_image["pixmap"]
                actual_position = self.calculate_actual_position(pixmap.size())
                
                # 使用实际坐标而不是预设位置的特殊常量
                self.watermark_position = actual_position
                
                # 更新当前图片的水印设置
                self.images[self.current_image_index]["watermark"]["position"] = QPoint(self.watermark_position)
                self.update_preview()
    
    def on_rotation_changed(self, angle):
        """旋转角度变化"""
        self.watermark_rotation = angle
        # 更新当前图片的水印设置
        if 0 <= self.current_image_index < len(self.images):
            self.images[self.current_image_index]["watermark"]["rotation"] = angle
        self.update_preview()
    
    def on_format_changed(self, format):
        """输出格式变化"""
        self.output_format = format
    
    def on_prefix_changed(self, prefix):
        """前缀变化"""
        self.output_prefix = prefix
    
    def on_suffix_changed(self, suffix):
        """后缀变化"""
        self.output_suffix = suffix
    
    def on_quality_changed(self, quality):
        """质量变化"""
        self.export_quality = quality
        self.quality_label.setText(f"{quality}%")
    
    def select_output_folder(self):
        """选择输出文件夹，并检查是否与原文件夹相同"""
        folder_path = QFileDialog.getExistingDirectory(self, "选择输出文件夹", self.output_folder)
        if folder_path:
            # 检查是否与原文件夹相同
            if self.prevent_overwrite:
                for image_info in self.images:
                    image_dir = os.path.dirname(image_info["path"])
                    if os.path.abspath(folder_path) == os.path.abspath(image_dir):
                        QMessageBox.warning(self, "警告", "为防止覆盖原图，不能选择原图片所在的文件夹作为输出文件夹！")
                        return
            
            self.output_folder = folder_path
            self.output_folder_edit.setText(folder_path)
    
    def on_preview_mouse_press(self, event):
        """预览区域鼠标按下事件"""
        if event.button() == Qt.LeftButton:
            self.is_dragging = True
            self.drag_start = event.pos()
    
    def on_preview_mouse_move(self, event):
        """预览区域鼠标移动事件"""
        if self.is_dragging:
            # 获取当前图片的实际尺寸和预览区域的缩放比例
            if 0 <= self.current_image_index < len(self.images):
                current_image = self.images[self.current_image_index]
                pixmap = current_image["pixmap"]
                
                # 计算缩放比例
                preview_size = self.preview_label.size()
                image_size = pixmap.size()
                
                scale_x = image_size.width() / preview_size.width()
                scale_y = image_size.height() / preview_size.height()
                
                # 如果当前位置是预设位置，先转换为实际坐标
                if (self.watermark_position.x() == self.RIGHT_POS or 
                    self.watermark_position.x() == self.CENTER_POS or
                    self.watermark_position.y() == self.BOTTOM_POS or
                    self.watermark_position.y() == self.CENTER_POS):
                    
                    # 计算预设位置的实际坐标
                    actual_position = self.calculate_actual_position(pixmap.size())
                    
                    # 将预设位置转换为实际坐标
                    self.watermark_position = actual_position
                    # 更新当前图片的水印设置
                    self.images[self.current_image_index]["watermark"]["position"] = QPoint(self.watermark_position)
                
                # 计算移动距离（考虑缩放比例）
                delta_x = event.pos().x() - self.drag_start.x()
                delta_y = event.pos().y() - self.drag_start.y()
                
                # 将预览区域的移动距离转换为实际图片的移动距离
                actual_delta_x = int(delta_x * scale_x)  # 转换为整数
                actual_delta_y = int(delta_y * scale_y)  # 转换为整数
                
                # 更新水印位置
                self.watermark_position.setX(self.watermark_position.x() + actual_delta_x)
                self.watermark_position.setY(self.watermark_position.y() + actual_delta_y)
                
                self.drag_start = event.pos()
                # 更新当前图片的水印设置
                self.images[self.current_image_index]["watermark"]["position"] = QPoint(self.watermark_position)
                self.update_preview()
    
    def on_preview_mouse_release(self, event):
        """预览区域鼠标释放事件"""
        if event.button() == Qt.LeftButton:
            self.is_dragging = False
    
    def calculate_actual_position(self, image_size):
        """计算实际水印位置"""
        # 获取水印文本的尺寸
        font = self.watermark_font
        font.setPointSize(self.watermark_size)
        font.setBold(self.watermark_is_bold)
        font.setItalic(self.watermark_is_italic)
        
        metrics = QFontMetrics(font)
        text_width = metrics.width(self.watermark_text)
        text_height = metrics.height()
        
        # 计算实际位置
        x = self.watermark_position.x()
        y = self.watermark_position.y()
        
        if x == self.RIGHT_POS:
            x = image_size.width() - text_width - 20  # 右对齐，留20像素边距
        elif x == self.CENTER_POS:
            x = (image_size.width() - text_width) // 2  # 水平居中
        
        if y == self.BOTTOM_POS:
            y = image_size.height() - text_height - 20  # 底部对齐，留20像素边距
        elif y == self.CENTER_POS:
            y = (image_size.height() - text_height) // 2  # 垂直居中
        
        return QPoint(x, y)
    
    def on_image_selected(self, item):
        """图片选择事件处理 - 增强实时预览功能"""
        if item:
            # 获取选中图片的索引
            self.current_image_index = self.image_list_widget.row(item)
            
            # 加载当前图片的水印设置
            if 0 <= self.current_image_index < len(self.images):
                image_info = self.images[self.current_image_index]
                watermark_settings = image_info["watermark"]
                
                # 更新当前水印设置
                self.watermark_text = watermark_settings["text"]
                self.watermark_position = watermark_settings["position"]
                self.watermark_color = watermark_settings["color"]
                self.watermark_opacity = watermark_settings["opacity"]
                self.watermark_size = watermark_settings["size"]
                self.watermark_rotation = watermark_settings["rotation"]
                self.watermark_is_bold = watermark_settings["is_bold"]
                self.watermark_is_italic = watermark_settings["is_italic"]
                
                # 如果当前位置是预设位置，转换为实际坐标
                # 注意：这里不再重复计算，因为add_images方法中已经计算过了
                # 只有在当前位置仍然是预设位置的特殊常量时才需要计算
                if (self.watermark_position.x() == self.RIGHT_POS or 
                    self.watermark_position.x() == self.CENTER_POS or
                    self.watermark_position.y() == self.BOTTOM_POS or
                    self.watermark_position.y() == self.CENTER_POS):
                    
                    # 计算实际位置
                    pixmap = image_info["pixmap"]
                    actual_position = self.calculate_actual_position(pixmap.size())
                    
                    # 使用实际坐标
                    self.watermark_position = actual_position
                    # 更新图片的水印设置
                    self.images[self.current_image_index]["watermark"]["position"] = QPoint(self.watermark_position)
                
                # 更新UI控件
                self.text_edit.setText(self.watermark_text)
                self.font_size_spin.setValue(self.watermark_size)
                self.opacity_slider.setValue(self.watermark_opacity)
                self.color_button.setStyleSheet(f"background-color: {self.watermark_color.name()};")
                self.bold_check.setChecked(self.watermark_is_bold)
                self.italic_check.setChecked(self.watermark_is_italic)
                self.rotation_spin.setValue(self.watermark_rotation)
            
            # 显示预览
            self.update_preview()
            
            # 更新状态栏显示当前图片信息
            if 0 <= self.current_image_index < len(self.images):
                image_info = self.images[self.current_image_index]
                self.statusBar().showMessage(f"当前预览: {os.path.basename(image_info['path'])}")
    
    def update_preview(self):
        """更新预览 - 增强实时预览功能"""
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
            
            # 使用当前水印位置，而不是重新计算
            actual_position = QPoint(self.watermark_position)
            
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
            
            # 更新预览标签的提示文本
            self.preview_label.setToolTip(f"当前预览: {os.path.basename(current_image['path'])}")
    
    def create_template_menu(self):
        """创建模板菜单"""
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
    
    def save_template(self):
        """保存当前设置为模板"""
        name, ok = QInputDialog.getText(self, "保存模板", "请输入模板名称:")
        if ok and name:
            # 保存当前设置
            template = {
                "watermark_text": self.watermark_text,
                "watermark_size": self.watermark_size,
                "watermark_opacity": self.watermark_opacity,
                "watermark_color": self.watermark_color.name(),
                "watermark_is_bold": self.watermark_is_bold,
                "watermark_is_italic": self.watermark_is_italic,
                "watermark_position": {
                    "x": self.watermark_position.x(),
                    "y": self.watermark_position.y()
                },
                "watermark_rotation": self.watermark_rotation
            }
            
            self.templates[name] = template
            self.save_templates()
            QMessageBox.information(self, "成功", f"模板 '{name}' 已保存")
    
    def load_template(self, name):
        """加载模板"""
        if name in self.templates:
            template = self.templates[name]
            
            # 应用模板设置
            self.watermark_text = template["watermark_text"]
            self.watermark_size = template["watermark_size"]
            self.watermark_opacity = template["watermark_opacity"]
            self.watermark_color = QColor(template["watermark_color"])
            self.watermark_is_bold = template["watermark_is_bold"]
            self.watermark_is_italic = template["watermark_is_italic"]
            self.watermark_position = QPoint(
                template["watermark_position"]["x"],
                template["watermark_position"]["y"]
            )
            self.watermark_rotation = template["watermark_rotation"]
            
            # 更新UI控件
            self.text_edit.setText(self.watermark_text)
            self.font_size_spin.setValue(self.watermark_size)
            self.opacity_slider.setValue(self.watermark_opacity)
            self.color_button.setStyleSheet(f"background-color: {self.watermark_color.name()};")
            self.bold_check.setChecked(self.watermark_is_bold)
            self.italic_check.setChecked(self.watermark_is_italic)
            self.rotation_spin.setValue(self.watermark_rotation)
            
            self.update_preview()
    
    def manage_templates(self):
        """管理模板"""
        if not self.templates:
            QMessageBox.information(self, "提示", "没有已保存的模板")
            return
        
        # 显示模板列表
        template_names = list(self.templates.keys())
        name, ok = QInputDialog.getItem(self, "管理模板", "选择要删除的模板:", template_names, 0, False)
        
        if ok and name:
            reply = QMessageBox.question(self, "确认删除", f"确定要删除模板 '{name}' 吗？",
                                       QMessageBox.Yes | QMessageBox.No)
            
            if reply == QMessageBox.Yes:
                del self.templates[name]
                self.save_templates()
                QMessageBox.information(self, "成功", f"模板 '{name}' 已删除")
    
    def load_templates(self):
        """加载模板文件"""
        if os.path.exists(self.template_file):
            try:
                with open(self.template_file, 'r', encoding='utf-8') as f:
                    self.templates = json.load(f)
            except:
                self.templates = {}
    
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
        
        # 防止覆盖原图检查
        if self.prevent_overwrite:
            for image_info in self.images:
                image_dir = os.path.dirname(image_info["path"])
                if os.path.abspath(self.output_folder) == os.path.abspath(image_dir):
                    QMessageBox.warning(self, "警告", "为防止覆盖原图，不能导出到原图片所在的文件夹！")
                    return
        
        # 确保输出文件夹存在
        os.makedirs(self.output_folder, exist_ok=True)
        
        # 处理每张图片
        success_count = 0
        
        for image_info in self.images:
            try:
                # 获取原始图片
                pixmap = image_info["pixmap"].copy()
                
                # 获取当前图片的水印设置
                watermark_settings = image_info["watermark"]
                
                # 创建可绘制的副本
                painter = QPainter(pixmap)
                painter.setOpacity(watermark_settings["opacity"] / 255.0)
                painter.setPen(watermark_settings["color"])
                
                # 设置字体
                font = self.watermark_font
                font.setPointSize(watermark_settings["size"])
                font.setBold(watermark_settings["is_bold"])
                font.setItalic(watermark_settings["is_italic"])
                painter.setFont(font)
                
                # 使用当前图片的水印位置，而不是重新计算
                actual_position = watermark_settings["position"]
                
                # 应用旋转
                if watermark_settings["rotation"] != 0:
                    painter.save()
                    painter.translate(actual_position.x(), actual_position.y())
                    painter.rotate(watermark_settings["rotation"])
                    painter.drawText(0, 0, watermark_settings["text"])
                    painter.restore()
                else:
                    painter.drawText(actual_position, watermark_settings["text"])
                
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
    
    def resizeEvent(self, event):
        """窗口大小变化事件"""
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