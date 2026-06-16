from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from citywalk_backend.services.route_service import RouteService
from client.widgets.themed_message_box import ThemedMessageBox as QMessageBox


ROLE_ROUTE_ID = Qt.ItemDataRole.UserRole


def _format_distance(distance):
    try:
        return f"{float(distance or 0):.1f} km"
    except (TypeError, ValueError):
        return "0.0 km"


def _format_duration(minutes):
    try:
        total = int(round(float(minutes or 0)))
    except (TypeError, ValueError):
        total = 0
    hours, mins = divmod(total, 60)
    if hours and mins:
        return f"{hours} h {mins} min"
    if hours:
        return f"{hours} h"
    return f"{mins} min"


class AuditDetailDialog(QDialog):
    def __init__(self, detail_data, parent=None):
        super().__init__(parent)
        self.data = detail_data
        self.setObjectName("auditDetailDialog")
        route = detail_data["route"]
        self.setWindowTitle(f"审核详情 - {route.get('route_name') or '未命名路线'}")
        self.resize(700, 760)
        self._build_ui()

    def _build_ui(self):
        route = self.data["route"]
        pois = self.data.get("pois") or []

        content = QWidget()
        content.setObjectName("auditDetailContent")
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(12)

        title = QLabel(route.get("route_name") or "未命名路线")
        title.setObjectName("auditDetailTitle")
        title.setWordWrap(True)

        meta = QLabel(
            "主题：{theme}    城市：{city}    作者：{creator}    状态：{status}".format(
                theme=route.get("theme_name") or "未分类",
                city=route.get("city_name") or "-",
                creator=route.get("creator_name") or "-",
                status=route.get("status") or "-",
            )
        )
        meta.setObjectName("auditDetailMeta")
        meta.setWordWrap(True)

        metrics = QLabel(
            "里程：{distance}    预计时长：{duration}    提交时间：{create_time}".format(
                distance=_format_distance(route.get("total_distance")),
                duration=_format_duration(route.get("estimated_duration")),
                create_time=str(route.get("create_time") or "-"),
            )
        )
        metrics.setObjectName("auditDetailMeta")
        metrics.setWordWrap(True)

        summary = self._build_section_text("路线简介", route.get("description") or "暂无简介")
        detail = self._build_section_text(
            "详细描述", route.get("detail_description") or "暂无详细描述"
        )
        culture = self._build_section_text(
            "文化背景", route.get("cultural_background") or "暂无文化背景"
        )
        tips = self._build_section_text("出行提示", route.get("tips") or "暂无出行提示")

        poi_title = QLabel(f"路线节点（共 {len(pois)} 个）")
        poi_title.setObjectName("sectionTitle")

        poi_list = QListWidget()
        poi_list.setObjectName("auditPoiList")
        poi_list.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        poi_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        poi_list.setSizeAdjustPolicy(QListWidget.SizeAdjustPolicy.AdjustToContents)
        for poi in pois:
            text = (
                "#{seq}  {name}\n"
                "类别：{category}    地址：{address}\n"
                "路段距离：{distance}    预计用时：{duration}\n"
                "备注：{note}"
            ).format(
                seq=poi.get("sequence_order") or "-",
                name=poi.get("poi_name") or "未命名地点",
                category=poi.get("category_name") or "-",
                address=poi.get("address") or "-",
                distance=_format_distance(poi.get("segment_distance")),
                duration=_format_duration(poi.get("estimated_time")),
                note=poi.get("note") or "无",
            )
            item = QListWidgetItem(text)
            poi_list.addItem(item)
        self._fit_poi_list_height(poi_list)

        close_button = QPushButton("关闭")
        close_button.setObjectName("primaryButton")
        close_button.clicked.connect(self.accept)

        content_layout.addWidget(title)
        content_layout.addWidget(meta)
        content_layout.addWidget(metrics)
        content_layout.addWidget(summary)
        content_layout.addWidget(detail)
        content_layout.addWidget(culture)
        content_layout.addWidget(tips)
        content_layout.addWidget(poi_title)
        content_layout.addWidget(poi_list)
        content_layout.addWidget(close_button, alignment=Qt.AlignmentFlag.AlignRight)
        content_layout.addStretch()

        scroll = QScrollArea()
        scroll.setObjectName("auditDetailScroll")
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(content)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.addWidget(scroll)

    def _fit_poi_list_height(self, poi_list):
        if poi_list.count() == 0:
            poi_list.setFixedHeight(72)
            return
        height = 12
        for index in range(poi_list.count()):
            height += poi_list.sizeHintForRow(index)
        height += 12 + (poi_list.count() - 1) * 8
        poi_list.setFixedHeight(max(72, height))

    def _build_section_text(self, title, content):
        section = QFrame()
        section.setObjectName("softPanel")

        heading = QLabel(title)
        heading.setObjectName("sectionTitle")

        body = QTextEdit()
        body.setObjectName("auditDetailBody")
        body.setReadOnly(True)
        body.setPlainText(content)
        body.setMinimumHeight(92)

        layout = QVBoxLayout(section)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(8)
        layout.addWidget(heading)
        layout.addWidget(body)
        return section


class AuditPage(QWidget):
    def __init__(self, current_user, parent=None, auto_load=True):
        super().__init__(parent)
        self.current_user = current_user
        self.route_service = RouteService()
        self.routes = []
        self._loaded = False
        self._build_ui()
        if auto_load:
            self.ensure_loaded()

    def _build_ui(self):
        eyebrow = QLabel("管理员")
        eyebrow.setObjectName("pageEyebrow")

        title = QLabel("路线审核")
        title.setObjectName("pageTitle")

        subtitle = QLabel("审核用户提交的路线，通过后将上线；如使用了自定义主题，也会同步写入主题库。")
        subtitle.setObjectName("pageSubtitle")
        subtitle.setWordWrap(True)

        panel = QFrame()
        panel.setObjectName("softPanel")
        panel.setMinimumHeight(520)
        panel.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        self.summary = QLabel("正在加载待审核路线...")
        self.summary.setObjectName("pageSubtitle")
        self.summary.setWordWrap(True)

        self.selection_summary = QLabel("已勾选 0 条")
        self.selection_summary.setObjectName("pageSubtitle")

        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels(
            ["", "ID", "路线", "主题", "城市", "作者", "提交时间", "操作"]
        )
        self.table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.itemSelectionChanged.connect(self._update_actions)
        self.table.itemChanged.connect(self._handle_item_changed)
        self.table.horizontalHeader().setStretchLastSection(False)
        self.table.verticalHeader().setVisible(False)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(3, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(7, QHeaderView.ResizeMode.ResizeToContents)

        self.refresh_button = QPushButton("刷新待审核路线")
        self.refresh_button.clicked.connect(self.refresh)

        self.check_all_button = QPushButton("全选")
        self.check_all_button.clicked.connect(self._toggle_check_all)
        self.check_all_button.setEnabled(False)

        self.approve_button = QPushButton("批量通过")
        self.approve_button.clicked.connect(self._approve_checked_routes)
        self.approve_button.setEnabled(False)

        self.reject_button = QPushButton("单条驳回")
        self.reject_button.clicked.connect(lambda: self._audit_selected(False))
        self.reject_button.setEnabled(False)

        actions = QHBoxLayout()
        actions.addWidget(self.refresh_button)
        actions.addWidget(self.check_all_button)
        actions.addWidget(self.selection_summary)
        actions.addStretch()
        actions.addWidget(self.reject_button)
        actions.addWidget(self.approve_button)

        panel_layout = QVBoxLayout(panel)
        panel_layout.setContentsMargins(18, 16, 18, 16)
        panel_layout.setSpacing(12)
        panel_layout.addWidget(self.summary)
        panel_layout.addWidget(self.table, 1)
        panel_layout.addLayout(actions)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 24, 26, 24)
        layout.setSpacing(12)
        layout.addWidget(eyebrow)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addWidget(panel, 1)

    def refresh(self):
        try:
            self.routes = self.route_service.list_pending_routes(self.current_user)
        except Exception as exc:
            QMessageBox.critical(self, "加载待审核路线失败", str(exc))
            self.routes = []
        self._fill_table()
        self._update_actions()
        self._loaded = True

    def ensure_loaded(self, force=False):
        if self._loaded and not force:
            return
        self.refresh()

    def _fill_table(self):
        self.table.blockSignals(True)
        self.table.clearContents()
        self.table.setRowCount(len(self.routes))
        for row, route in enumerate(self.routes):
            check_item = QTableWidgetItem("")
            check_item.setFlags(
                Qt.ItemFlag.ItemIsEnabled
                | Qt.ItemFlag.ItemIsUserCheckable
                | Qt.ItemFlag.ItemIsSelectable
            )
            check_item.setCheckState(Qt.CheckState.Unchecked)
            check_item.setData(ROLE_ROUTE_ID, route["route_id"])
            self.table.setItem(row, 0, check_item)

            values = [
                route["route_id"],
                route["route_name"],
                route.get("theme_name") or "未分类",
                route.get("city_name") or "-",
                route.get("creator_name") or "-",
                str(route.get("create_time") or ""),
            ]
            for offset, value in enumerate(values, start=1):
                item = QTableWidgetItem(str(value))
                if offset == 1:
                    item.setData(ROLE_ROUTE_ID, route["route_id"])
                self.table.setItem(row, offset, item)

            detail_button = QPushButton("查看详情")
            detail_button.setObjectName("auditDetailButton")
            detail_button.clicked.connect(
                lambda _checked=False, route_id=route["route_id"]: self._show_detail(route_id)
            )
            self.table.setCellWidget(row, 7, detail_button)

        self.table.blockSignals(False)
        self.summary.setText(
            f"当前共有 {len(self.routes)} 条待审核路线。"
            if self.routes
            else "当前没有待审核路线。"
        )
        self._update_selection_summary()

    def _selected_route_id(self):
        row = self.table.currentRow()
        if row < 0:
            return None
        item = self.table.item(row, 1)
        if item is None:
            return None
        return item.data(ROLE_ROUTE_ID)

    def _checked_route_ids(self):
        route_ids = []
        for row in range(self.table.rowCount()):
            item = self.table.item(row, 0)
            if item and item.checkState() == Qt.CheckState.Checked:
                route_id = item.data(ROLE_ROUTE_ID)
                if route_id is not None:
                    route_ids.append(route_id)
        return route_ids

    def _handle_item_changed(self, item):
        if item.column() != 0:
            return
        self._update_actions()

    def _update_selection_summary(self):
        checked_count = len(self._checked_route_ids())
        self.selection_summary.setText(f"已勾选 {checked_count} 条")

    def _update_actions(self):
        checked_ids = self._checked_route_ids()
        total_count = self.table.rowCount()
        self.approve_button.setEnabled(bool(checked_ids))
        self.check_all_button.setEnabled(total_count > 0)
        self.check_all_button.setText(
            "取消全选" if total_count > 0 and len(checked_ids) == total_count else "全选"
        )
        self.reject_button.setEnabled(self._selected_route_id() is not None)
        self._update_selection_summary()

    def _toggle_check_all(self):
        total_count = self.table.rowCount()
        if total_count == 0:
            return
        should_check = len(self._checked_route_ids()) != total_count
        self.table.blockSignals(True)
        for row in range(total_count):
            item = self.table.item(row, 0)
            if item is not None:
                item.setCheckState(
                    Qt.CheckState.Checked if should_check else Qt.CheckState.Unchecked
                )
        self.table.blockSignals(False)
        self._update_actions()

    def _show_detail(self, route_id):
        try:
            detail = self.route_service.get_route_detail_for_admin(self.current_user, route_id)
        except Exception as exc:
            QMessageBox.critical(self, "加载路线详情失败", str(exc))
            return
        dialog = AuditDetailDialog(detail, self)
        dialog.exec()

    def _approve_checked_routes(self):
        route_ids = self._checked_route_ids()
        if not route_ids:
            return

        success_count = 0
        failed = []
        for route_id in route_ids:
            try:
                self.route_service.audit_route(self.current_user, route_id, approved=True)
                success_count += 1
            except Exception as exc:
                failed.append(f"#{route_id}: {exc}")

        if failed:
            QMessageBox.warning(
                self,
                "批量通过部分失败",
                "成功通过 {success} 条，失败 {failed_count} 条。\n{details}".format(
                    success=success_count,
                    failed_count=len(failed),
                    details="\n".join(failed[:6]),
                ),
            )
        else:
            QMessageBox.information(
                self,
                "审核完成",
                f"已通过 {success_count} 条路线。",
            )
        self.refresh()

    def _audit_selected(self, approved):
        route_id = self._selected_route_id()
        if route_id is None:
            return
        try:
            self.route_service.audit_route(self.current_user, route_id, approved=approved)
        except Exception as exc:
            QMessageBox.critical(self, "审核失败", str(exc))
            return
        QMessageBox.information(
            self,
            "审核完成",
            "路线已通过审核。" if approved else "路线已驳回，状态已退回为草稿。",
        )
        self.refresh()
