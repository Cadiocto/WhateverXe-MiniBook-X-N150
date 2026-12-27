// SPDX-License-Identifier: MIT
#ifndef N150_ORACLE_H
#define N150_ORACLE_H
#include "scene.h"

struct n150_pixels { GLubyte rgba[SCENE_W * SCENE_H][4]; };
struct n150_counts {
	unsigned near, far, occluded, mixed, background;
	unsigned bad_light, bad_coverage, bad_turn, fractional;
};
int n150_verify_pixels(const struct n150_scene *, unsigned frame, bool top,
    const struct n150_pixels *desktop, const struct n150_pixels *panel,
    struct n150_counts *);
#endif
