"""Лабораторная №10. Зелёный треугольник на чёрном фоне."""

from contextlib import ExitStack, contextmanager
from ctypes import c_float, c_void_p, sizeof

import OpenGL

# После каждого вызова сами проверяем glGetError в gl_call.
OpenGL.ERROR_CHECKING = False
from OpenGL import GL


# Три вершины, по два числа (x, y) на вершину.
VERTICES = (
    (-0.60, -0.43),
    ( 0.60, -0.43),
    ( 0.00,  0.61),
)
COMPONENTS_PER_VERTEX = 2

# На вход каждой вершины приходит position из VBO.
# При w = 1 деление на w оставляет x и y без изменений.
VERTEX_SOURCE = """#version 150 core
in vec2 position;

void main() {
    gl_Position = vec4(position, 0.0, 1.0);
}
"""

# Для каждого фрагмента внутри треугольника выдаём зелёный RGBA.
FRAGMENT_SOURCE = """#version 150 core
out vec4 pixel_color;

void main() {
    pixel_color = vec4(0.0, 1.0, 0.0, 1.0);
}
"""


def compile_shader(shader_type, source, shader_cleanup):
    shader = gl_call(GL.glCreateShader, shader_type)
    if shader == 0:
        raise RuntimeError(f'Не удалось создать шейдер {shader_type}.')
    shader_cleanup.callback(gl_call, GL.glDeleteShader, shader)

    gl_call(GL.glShaderSource, shader, source)
    gl_call(GL.glCompileShader, shader)
    require_status(
        shader, GL.GL_COMPILE_STATUS, GL.glGetShaderiv, GL.glGetShaderInfoLog,
        f'Ошибка компиляции шейдера {shader_type}',
    )
    return shader


def create_program(cleanup):
    with ExitStack() as shader_cleanup:
        vertex = compile_shader(GL.GL_VERTEX_SHADER, VERTEX_SOURCE, shader_cleanup)
        fragment = compile_shader(GL.GL_FRAGMENT_SHADER, FRAGMENT_SOURCE, shader_cleanup)

        # Линковка соединяет два шейдера в одну программу.
        program = gl_call(GL.glCreateProgram)
        if program == 0:
            raise RuntimeError('Не удалось создать шейдерную программу.')
        cleanup.callback(gl_call, GL.glDeleteProgram, program)
        gl_call(GL.glAttachShader, program, vertex)
        gl_call(GL.glAttachShader, program, fragment)
        gl_call(GL.glLinkProgram, program)
        require_status(
            program, GL.GL_LINK_STATUS, GL.glGetProgramiv, GL.glGetProgramInfoLog,
            'Ошибка линковки шейдерной программы',
        )

        # После линковки программу можно использовать без объектов шейдеров.
        gl_call(GL.glDetachShader, program, vertex)
        gl_call(GL.glDetachShader, program, fragment)
    return program


@contextmanager
def triangle_resources():
    """Подготавливает программу, VAO и VBO и удаляет их при выходе."""
    with ExitStack() as cleanup:
        program = create_program(cleanup)

        position = gl_call(GL.glGetAttribLocation, program, 'position')
        if position == -1:
            raise RuntimeError('В шейдерной программе нет активного атрибута position.')

        vbo = gl_call(GL.glGenBuffers, 1)
        cleanup.callback(gl_call, GL.glDeleteBuffers, 1, [vbo])
        vao = gl_call(GL.glGenVertexArrays, 1)
        cleanup.callback(gl_call, GL.glDeleteVertexArrays, 1, [vao])

        # Превращаем три пары координат в массив из шести float для OpenGL.
        coordinates = [value for vertex in VERTICES for value in vertex]
        data = (c_float * len(coordinates))(*coordinates)
        gl_call(GL.glBindVertexArray, vao)
        gl_call(GL.glBindBuffer, GL.GL_ARRAY_BUFFER, vbo)
        gl_call(GL.glBufferData, GL.GL_ARRAY_BUFFER, sizeof(data), data, GL.GL_STATIC_DRAW)

        # VAO запоминает VBO и формат position. Шаг 0 означает плотную упаковку.
        # Нулевое смещение означает, что чтение начинается с первого байта VBO.
        gl_call(GL.glEnableVertexAttribArray, position)
        gl_call(
            GL.glVertexAttribPointer, position, COMPONENTS_PER_VERTEX,
            GL.GL_FLOAT, GL.GL_FALSE, 0, c_void_p(0),
        )
        gl_call(GL.glBindBuffer, GL.GL_ARRAY_BUFFER, 0)
        gl_call(GL.glBindVertexArray, 0)

        yield program, vao


def draw_frame(program, vao, width, height):
    # Квадратная область вывода сохраняет пропорции при изменении окна.
    side = min(width, height)
    gl_call(GL.glViewport, (width - side) // 2, (height - side) // 2, side, side)
    gl_call(GL.glClearColor, 0.0, 0.0, 0.0, 1.0)
    gl_call(GL.glClear, GL.GL_COLOR_BUFFER_BIT)

    gl_call(GL.glUseProgram, program)
    gl_call(GL.glBindVertexArray, vao)
    try:
        # GL_TRIANGLES собирает один треугольник из трёх вершин, начиная с нулевой.
        gl_call(GL.glDrawArrays, GL.GL_TRIANGLES, 0, len(VERTICES))
    finally:
        gl_call(GL.glBindVertexArray, 0)
        gl_call(GL.glUseProgram, 0)


ERROR_NAMES = {
    GL.GL_INVALID_ENUM: 'GL_INVALID_ENUM',
    GL.GL_INVALID_VALUE: 'GL_INVALID_VALUE',
    GL.GL_INVALID_OPERATION: 'GL_INVALID_OPERATION',
    GL.GL_INVALID_FRAMEBUFFER_OPERATION: 'GL_INVALID_FRAMEBUFFER_OPERATION',
    GL.GL_OUT_OF_MEMORY: 'GL_OUT_OF_MEMORY',
}


def check_gl(operation):
    """Считывает все ошибки, которые OpenGL накопил при выполнении вызова."""
    errors = []
    code = GL.glGetError()
    while code != GL.GL_NO_ERROR:
        errors.append(ERROR_NAMES.get(code, f'0x{code:04X}'))
        code = GL.glGetError()
    if errors:
        raise RuntimeError(f'{operation} · {", ".join(errors)}')


def gl_call(function, *args):
    result = function(*args)
    check_gl(function.__name__)
    return result


def require_status(handle, status, read_status, read_log, message):
    # Компиляция или линковка могут завершиться неудачно без ошибки glGetError.
    if not gl_call(read_status, handle, status):
        log = gl_call(read_log, handle)
        if isinstance(log, bytes):
            log = log.decode('utf-8', errors='replace')
        raise RuntimeError(f'{message}.\n{str(log).strip()}')
