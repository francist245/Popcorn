import pygame


class RenderCache:
    def __init__(self):
        self.fonts = {}
        self.surfaces = {}

    def font(self, size):
        if size not in self.fonts:
            self.fonts[size] = pygame.font.Font(None, size)
        return self.fonts[size]

    def translucent_rect(self, width, height, color):
        key = ("rect", width, height, color)
        if key not in self.surfaces:
            surface = pygame.Surface((width, height), pygame.SRCALPHA)
            surface.fill(color)
            self.surfaces[key] = surface
        return self.surfaces[key]

    def circle(self, radius, color, width=0):
        key = ("circle", radius, color, width)
        if key not in self.surfaces:
            surface = pygame.Surface(
                (radius * 2 + 4, radius * 2 + 4), pygame.SRCALPHA)
            pygame.draw.circle(
                surface, color, (radius + 2, radius + 2), radius, width)
            self.surfaces[key] = surface
        return self.surfaces[key]
