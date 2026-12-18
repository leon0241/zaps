# pyright: reportUnusedCallResult=false
# ^ ignore discarded variable call in pyright
from nicegui import ui;

from server import server;

def root() -> None:

    with ui.header(elevated=True).style('background-color: #3874c8').classes('items-center justify-between'):
        ui.label('HEADER')

    with ui.page_sticky(position='bottom-left', x_offset=20, y_offset=20):
        ui.button('Return to Home', on_click=lambda: ui.navigate.to("/"))

    ui.sub_pages({
        '/': index,
        '/admin': admin
        })

def index() -> None:
    # ui.label("Zap!").on("click", lambda: ui.navigate.to('/admin'))
    ui.button("Zap!").on_click(server)

def admin() -> None:
    ui.label("You shouldn't be here..")


ui.run(root)
