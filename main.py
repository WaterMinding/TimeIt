"""TimeIt: a small time tracking app built with Flet and SQLModel."""
from datetime import datetime

import flet as ft

from store import Store, format_duration, item_average

TITLE = "TimeIt"


def format_time(timestamp: float) -> str:
    """Format an epoch timestamp as a short local date and time."""
    moment = datetime.fromtimestamp(timestamp)
    return moment.strftime("%m-%d %H:%M")


def main(page: ft.Page):
    page.title = TITLE
    page.padding = 16
    store = Store()

    # None shows the item list; an int shows the detail of that item.
    state: dict = {"item_id": None}
    body = ft.Column(expand=True, spacing=12, scroll=ft.ScrollMode.AUTO)

    def render():
        body.controls.clear()
        if state["item_id"] is None:
            body.controls.extend(item_list_view())
        else:
            body.controls.extend(detail_view(state["item_id"]))
        page.update()

    def go_main():
        state["item_id"] = None
        render()

    def go_detail(item_id: int):
        state["item_id"] = item_id
        render()

    def toggle_item(item_id: int):
        item = store.get_item(item_id)
        if item is None:
            return
        if item.started_at is None:
            store.start_item(item_id)
        else:
            store.stop_item(item_id)
        render()

    def toggle_button(item):
        if item.started_at is None:
            icon, label = ft.Icons.PLAY_ARROW, "开始"
        else:
            icon, label = ft.Icons.STOP, "结束"
        return ft.FilledButton(
            content=label,
            icon=icon,
            on_click=lambda e: toggle_item(item.id),
        )

    def close_dialog():
        page.pop_dialog()
        page.update()

    def delete_record(record_id: int):
        store.delete_record(record_id)
        render()

    def open_item_dialog(item_id: int | None = None):
        item = store.get_item(item_id) if item_id else None
        field = ft.TextField(
            label="事项名称",
            value=item.name if item else "",
            autofocus=True,
        )

        def save(e):
            name = field.value.strip()
            if not name:
                return
            if item:
                store.rename_item(item.id, name)
            else:
                store.add_item(name)
            close_dialog()
            render()

        field.on_submit = save
        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text("编辑事项" if item else "新建事项"),
                content=field,
                actions=[
                    ft.TextButton(
                        content="取消",
                        on_click=lambda e: close_dialog(),
                    ),
                    ft.FilledButton(content="保存", on_click=save),
                ],
            )
        )
        page.update()

    def confirm_delete_item(item):
        def do_delete(e):
            if state["item_id"] == item.id:
                state["item_id"] = None
            store.delete_item(item.id)
            close_dialog()
            render()

        page.show_dialog(
            ft.AlertDialog(
                modal=True,
                title=ft.Text("删除事项"),
                content=ft.Text(
                    f"确定删除「{item.name}」及其所有时间记录？"
                ),
                actions=[
                    ft.TextButton(
                        content="取消",
                        on_click=lambda e: close_dialog(),
                    ),
                    ft.FilledButton(content="删除", on_click=do_delete),
                ],
            )
        )
        page.update()

    def item_card(item):
        average = item_average(item)
        if average is None:
            summary = "暂无记录"
        else:
            count = len(item.records)
            summary = f"平均：{format_duration(average)} · 共 {count} 次"
        if item.started_at is not None:
            summary += f" · {format_time(item.started_at)} 开始"

        title = ft.Column(
            spacing=2,
            expand=True,
            controls=[
                ft.Text(
                    item.name,
                    size=18,
                    weight=ft.FontWeight.W_600,
                ),
                ft.Text(summary, size=13),
            ],
        )
        header = ft.Row(controls=[title, toggle_button(item)])
        actions = ft.Row(
            alignment=ft.MainAxisAlignment.END,
            controls=[
                ft.TextButton(
                    content="记录",
                    on_click=lambda e: go_detail(item.id),
                ),
                ft.TextButton(
                    content="编辑",
                    on_click=lambda e: open_item_dialog(item.id),
                ),
                ft.TextButton(
                    content="删除",
                    on_click=lambda e: confirm_delete_item(item),
                ),
            ],
        )
        return ft.Card(
            content=ft.Container(
                padding=12,
                content=ft.Column(
                    spacing=4,
                    controls=[header, actions],
                ),
            )
        )

    def item_list_view():
        controls = [
            ft.Text(TITLE, size=28, weight=ft.FontWeight.BOLD),
            ft.FilledButton(
                content="＋ 新建事项",
                icon=ft.Icons.ADD,
                on_click=lambda e: open_item_dialog(),
            ),
        ]
        items = store.list_items()
        if not items:
            controls.append(ft.Text("还没有事项，点上面的按钮新建一个"))
        for item in items:
            controls.append(item_card(item))
        return controls

    def record_row(record):
        text = (
            f"{format_time(record.start)} → "
            f"{format_time(record.end)} · "
            f"{format_duration(record.end - record.start)}"
        )
        return ft.Row(
            controls=[
                ft.Text(text, expand=True),
                ft.IconButton(
                    icon=ft.Icons.DELETE_OUTLINE,
                    tooltip="删除这条记录",
                    on_click=lambda e: delete_record(record.id),
                ),
            ]
        )

    def detail_view(item_id: int):
        item = store.get_item(item_id)
        if item is None:
            state["item_id"] = None
            return item_list_view()
        header = ft.Row(
            controls=[
                ft.IconButton(
                    icon=ft.Icons.ARROW_BACK,
                    tooltip="返回",
                    on_click=lambda e: go_main(),
                ),
                ft.Text(
                    item.name,
                    size=22,
                    weight=ft.FontWeight.BOLD,
                    expand=True,
                ),
                toggle_button(item),
            ]
        )
        controls = [
            header,
            ft.Text("时间记录", size=16,
                    weight=ft.FontWeight.W_600),
        ]
        if not item.records:
            controls.append(ft.Text("还没有记录"))
        records = sorted(
            item.records, key=lambda r: r.start, reverse=True
        )
        for record in records:
            controls.append(record_row(record))
            controls.append(ft.Divider(height=1))
        return controls

    page.add(body)
    render()


if __name__ == "__main__":
    ft.run(main)

