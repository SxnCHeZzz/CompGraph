"""Запуск лабораторной №10 в окне GLFW."""

import glfw

from triangle import draw_frame, triangle_resources


def glfw_error():
    code, message = glfw.get_error()
    detail = message.decode('utf-8', errors='replace') if message else 'причина неизвестна'
    return f'GLFW {code} · {detail}'


def close_on_escape(window, key, scancode, action, mods):
    if key == glfw.KEY_ESCAPE and action == glfw.PRESS:
        glfw.set_window_should_close(window, True)


def render_loop(window, program, vao):
    while not glfw.window_should_close(window):
        width, height = glfw.get_framebuffer_size(window)
        if min(width, height) == 0:
            glfw.wait_events()
            continue
        draw_frame(program, vao, width, height)
        glfw.swap_buffers(window)
        glfw.poll_events()


def main():
    if not glfw.init():
        raise RuntimeError(glfw_error())
    try:
        glfw.window_hint(glfw.CONTEXT_VERSION_MAJOR, 3)
        glfw.window_hint(glfw.CONTEXT_VERSION_MINOR, 2)
        glfw.window_hint(glfw.OPENGL_PROFILE, glfw.OPENGL_CORE_PROFILE)
        glfw.window_hint(glfw.OPENGL_FORWARD_COMPAT, glfw.TRUE)
        window = glfw.create_window(720, 640, 'ЛР 10 · Зелёный треугольник', None, None)
        if not window:
            raise RuntimeError(glfw_error())
        try:
            glfw.make_context_current(window)
            glfw.swap_interval(1)
            glfw.set_key_callback(window, close_on_escape)
            with triangle_resources() as (program, vao):
                render_loop(window, program, vao)
        finally:
            glfw.destroy_window(window)
    finally:
        glfw.terminate()


if __name__ == '__main__':
    try:
        main()
    except RuntimeError as error:
        raise SystemExit(str(error)) from None
