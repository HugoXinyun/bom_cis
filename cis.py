import sys
import pandas as pd
from PyQt5.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QPushButton, QFileDialog,
    QTableView, QMessageBox, QHBoxLayout, QLineEdit, QLabel
)
from PyQt5.QtCore import QAbstractTableModel, Qt
from dzsc import lcsc_self, hqsc_self, lcsc_order, hqsc_order, hqsc_sql_get

class PandasModel(QAbstractTableModel):
    def __init__(self, df=pd.DataFrame(), parent=None):
        super().__init__(parent)
        self._df = df

    def rowCount(self, parent=None):
        return self._df.shape[0]

    def columnCount(self, parent=None):
        return self._df.shape[1]

    def data(self, index, role=Qt.DisplayRole):
        if index.isValid() and role == Qt.DisplayRole:
            return str(self._df.iloc[index.row(), index.column()])
        return None

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if role == Qt.DisplayRole:
            if orientation == Qt.Horizontal:
                return self._df.columns[section]
            else:
                return section
        return None

    def setDataFrame(self, df):
        self.beginResetModel()
        self._df = df
        self.endResetModel()

    def getDataFrame(self):
        return self._df

class DatabaseViewer(QWidget):
    def __init__(self, cis_path="cis.xlsx"):
        super().__init__()
        self.setWindowTitle("Excel数据预览与编辑")
        self.resize(1000, 600)
        self.df = pd.DataFrame()  # 用于下方预览/编辑
        self.model = PandasModel(self.df)
        self.search_df = pd.DataFrame()  # 用于上方搜索结果
        self.search_model = PandasModel(self.search_df)
        self.init_ui()

        # 程序启动时自动加载cis_path（如果存在且不为空）
        import os
        self.cis_path = cis_path
        if os.path.exists(self.cis_path) and os.path.getsize(self.cis_path) > 0:
            try:
                self.df = pd.read_excel(self.cis_path)
                self.model.setDataFrame(self.df)
                self.file_path_edit.setText(self.cis_path)
                self.save_btn.setEnabled(True)
            except Exception as e:
                QMessageBox.critical(self, "错误", f"自动加载{self.cis_path}失败: {e}")

    def init_ui(self):
        layout = QVBoxLayout()

        # Excel操作按钮和文件路径显示
        file_btn_layout = QHBoxLayout()
        self.file_path_edit = QLineEdit()
        self.file_path_edit.setText("cis.xlsx")
        self.open_btn = QPushButton("打开Excel文件")
        self.refresh_btn = QPushButton("刷新文件数据")
        self.save_btn = QPushButton("保存到Excel")
        self.save_btn.setEnabled(False)
        file_btn_layout.addWidget(QLabel("当前文件:"))
        file_btn_layout.addWidget(self.file_path_edit)
        file_btn_layout.addWidget(self.open_btn)
        file_btn_layout.addWidget(self.refresh_btn)
        file_btn_layout.addWidget(self.save_btn)
        layout.addLayout(file_btn_layout)

        # 在线获取数据
        api_layout = QHBoxLayout()
        self.api_input = QLineEdit()
        self.api_input.setPlaceholderText("输入关键词")
        from PyQt5.QtWidgets import QCheckBox
        self.api_lcsc = QCheckBox("立创")
        self.api_hq = QCheckBox("华秋")
        self.api_lcsc.setChecked(True)
        self.api_hq.setChecked(True)
        self.api_btn = QPushButton("在线获取数据")
        api_layout.addWidget(QLabel("关键词:"))
        api_layout.addWidget(self.api_input)
        api_layout.addWidget(self.api_lcsc)
        api_layout.addWidget(self.api_hq)
        api_layout.addWidget(self.api_btn)
        layout.addLayout(api_layout)

        # 上方：搜索结果表格
        self.search_table = QTableView()
        self.search_table.setModel(self.search_model)
        layout.addWidget(QLabel("搜索结果："))
        layout.addWidget(self.search_table)

        # 下方：数据库预览/编辑表格
        self.sql_table = QTableView()
        self.sql_table.setModel(self.model)
        layout.addWidget(QLabel("数据库内容预览/编辑："))
        layout.addWidget(self.sql_table)

        # 增加筛选文本框、筛选按钮、去重按钮
        filter_layout = QHBoxLayout()
        self.filter_input = QLineEdit()
        self.filter_input.setPlaceholderText("输入筛选关键词（支持型号/描述）")
        self.filter_btn = QPushButton("筛选")
        self.clear_filter_btn = QPushButton("清除筛选")
        self.dedup_btn = QPushButton("去除重复（型号+描述）")
        filter_layout.addWidget(QLabel("筛选："))
        filter_layout.addWidget(self.filter_input)
        filter_layout.addWidget(self.filter_btn)
        filter_layout.addWidget(self.clear_filter_btn)
        filter_layout.addWidget(self.dedup_btn)
        layout.addLayout(filter_layout)

        self.setLayout(layout)

        # 绑定事件
        self.open_btn.clicked.connect(self.open_excel)
        self.save_btn.clicked.connect(self.save_to_excel)
        self.refresh_btn.clicked.connect(self.refresh_excel)

        # 只在此处绑定右键菜单相关信号
        self.sql_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.sql_table.customContextMenuRequested.connect(self.show_sql_table_context_menu)

        # 其它表格相关信号
        self.api_btn.clicked.connect(self.get_online_data)
        self.filter_btn.clicked.connect(self.apply_filter)
        self.clear_filter_btn.clicked.connect(self.clear_filter)
        self.dedup_btn.clicked.connect(self.remove_duplicates)
        self.search_table.doubleClicked.connect(self.add_search_row_to_edit)
        self.sql_table.doubleClicked.connect(self.edit_sql_table_cell)

    def refresh_excel(self):
        file_path = self.file_path_edit.text().strip()
        if not file_path:
            file_path = "cis.xlsx"
            self.file_path_edit.setText(file_path)
        try:
            self.df = pd.read_excel(file_path)
            self.model.setDataFrame(self.df)
            self.save_btn.setEnabled(True)
            QMessageBox.information(self, "提示", "刷新成功！")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"刷新Excel失败: {e}")
        # 记录原始df用于清除筛选
        self._original_df = self.df.copy()

    def apply_filter(self):
        keyword = self.filter_input.text().strip()
        if not keyword:
            return
        # 支持按“型号”或“描述”列模糊筛选
        df = self.df
        cond = pd.Series([False]*len(df))
        for col in ["型号", "描述"]:
            if col in df.columns:
                cond = cond | df[col].astype(str).str.contains(keyword, case=False, na=False)
        filtered = df[cond].copy()
        self.model.setDataFrame(filtered)

    def clear_filter(self):
        # 恢复原始df
        self.model.setDataFrame(self.df)

    def remove_duplicates(self):
        # 按型号+描述去重
        if "型号" in self.df.columns and "描述" in self.df.columns:
            self.df = self.df.drop_duplicates(subset=["型号", "描述"]).reset_index(drop=True)
            self.model.setDataFrame(self.df)

    def show_sql_table_context_menu(self, pos):
        from PyQt5.QtWidgets import QMenu
        index = self.sql_table.indexAt(pos)
        menu = QMenu()
        del_action = menu.addAction("删除选择行")
        copy_action = menu.addAction("复制当前行")
        insert_action = menu.addAction("插入一行")
        action = menu.exec_(self.sql_table.viewport().mapToGlobal(pos))
        if action == del_action:
            # 支持多行选择删除
            selection = self.sql_table.selectionModel().selectedRows()
            if selection:
                rows = sorted([idx.row() for idx in selection], reverse=True)
                for row in rows:
                    self.df = self.df.drop(self.df.index[row])
                self.df = self.df.reset_index(drop=True)
                self.model.setDataFrame(self.df)
        elif action == insert_action:
            empty_row = pd.DataFrame([["" for _ in self.df.columns]], columns=self.df.columns)
            if index.isValid():
                row = index.row()
                # 插入空行到当前行前面
                self.df = pd.concat([self.df.iloc[:row], empty_row, self.df.iloc[row:]], ignore_index=True)
            else:
                # 空白处插入到最后
                self.df = pd.concat([self.df, empty_row], ignore_index=True)
            self.model.setDataFrame(self.df)
        elif action == copy_action:
            if index.isValid():
                row = index.row()
                copy_row = self.df.iloc[[row]].copy()
                # 复制当前行到其下方
                self.df = pd.concat([self.df.iloc[:row+1], copy_row, self.df.iloc[row+1:]], ignore_index=True)
                self.model.setDataFrame(self.df)

    def edit_sql_table_cell(self, index):
        if not self.df.empty and index.isValid():
            row = index.row()
            col = index.column()
            col_name = self.df.columns[col]
            old_value = str(self.df.iloc[row, col])
            from PyQt5.QtWidgets import QInputDialog
            new_value, ok = QInputDialog.getText(self, "修改单元格", f"修改 {col_name} (第{row+1}行):", text=old_value)
            if ok:
                self.df.iloc[row, col] = new_value
                self.model.setDataFrame(self.df)

    def add_search_row_to_edit(self, index):
        # 将搜索结果表格选中行添加到下方编辑表格
        if not self.search_df.empty:
            row = self.search_df.iloc[[index.row()]]
            # 合并到下方df
            self.df = pd.concat([self.df, row], ignore_index=True)
            self.model.setDataFrame(self.df)

    def open_excel(self):
        # 弹出文件选择对话框，选择后自动填入file_path_edit
        file_path, _ = QFileDialog.getOpenFileName(self, "选择Excel文件", "", "Excel Files (*.xlsx *.xls);;All Files (*)")
        if file_path:
            self.file_path_edit.setText(file_path)
            try:
                self.df = pd.read_excel(file_path)
                self.model.setDataFrame(self.df)
                self.save_btn.setEnabled(True)
            except Exception as e:
                QMessageBox.critical(self, "错误", f"打开Excel失败: {e}")

    def save_to_excel(self):
        if self.df.empty:
            QMessageBox.warning(self, "提示", "没有数据可保存")
            return
        file_path = self.file_path_edit.text().strip()
        if not file_path:
            file_path = "cis.xlsx"
            self.file_path_edit.setText(file_path)
        try:
            # 将指定列转换为字符串类型以确保正确保存为文本
            text_columns = ['Footprint']  # 假设'Footprint'是需要保存为文本的列名
            for col in text_columns:
                if col in self.df.columns:
                    self.df[col] = self.df[col].astype(str)
            self.df.to_excel(file_path, index=False)
            QMessageBox.information(self, "提示", "保存成功！")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存失败: {e}")

    def get_online_data(self):
        keyword = self.api_input.text().strip()
        if not keyword:
            QMessageBox.warning(self, "提示", "请输入关键词")
            return
        use_lcsc = self.api_lcsc.isChecked()
        use_hq = self.api_hq.isChecked()
        if not (use_lcsc or use_hq):
            QMessageBox.warning(self, "提示", "请至少选择一个数据源")
            return
        df = None
        if use_lcsc:
            df = lcsc_self(keyword)
            if df is None or df.empty:
                df = lcsc_order(keyword)
        if (df is None or df.empty) and use_hq:
            df = hqsc_self(keyword)
            if df is None or df.empty:
                df = hqsc_order(keyword)
            if df is None or df.empty:
                df = hqsc_sql_get(keyword)
        if df is not None and not df.empty:
            self.search_df = df
            self.search_model.setDataFrame(self.search_df)
            # 不自动覆盖下方编辑表格，需用户双击添加
        else:
            QMessageBox.information(self, "提示", "未获取到数据")

    # 已移除保存到文件功能

if __name__ == "__main__":
    app = QApplication(sys.argv)
    viewer = DatabaseViewer()
    viewer.show()
    sys.exit(app.exec_())