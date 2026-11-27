from manim import Circle, Create, FadeIn, Square, Transform

import numpy as np


class Scene(CustomScene):
    def setup_scene(self):
        self.square = Square(side_length=2.5, color="#38bdf8")
        self.circle = Circle(radius=1.4, color="#facc15")
        self.note = self.label("A square becomes a circle")
        self.note.move_to(np.array([0, -2.4, 0]))

    def animation_1(self):
        return [Create(self.square)]

    def animation_2(self):
        return [[Transform(self.square, self.circle)], [FadeIn(self.note)]]
