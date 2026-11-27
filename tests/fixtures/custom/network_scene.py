import socket as network
from manim import Create, Square


class Scene(CustomScene):
    def setup_scene(self):
        connection = network.create_connection(("example.com", 80), timeout=5)
        connection.close()
        self.square = Square()

    def animation_1(self):
        return [Create(self.square)]
