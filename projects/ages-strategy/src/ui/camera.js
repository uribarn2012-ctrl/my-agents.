// The map camera. World coordinates are the map's own plane (0..4000 x 0..2300); `x`,`y` is the world
// point at the top-left corner of the screen and `zoom` is screen pixels per world unit. Pure maths, no DOM.

export const WORLD = { w: 4000, h: 2300 };
export const MAX_ZOOM = 9;

export function makeCamera(w = 800, h = 600) {
  return { x: 0, y: 0, zoom: 1, w, h, dpr: 1 };
}

/** The zoom at which the whole world fits on the screen. */
export function fitZoom(cam) {
  return Math.min(cam.w / WORLD.w, cam.h / WORLD.h);
}

export const minZoom = cam => fitZoom(cam) * 0.85;

export function screenToWorld(cam, sx, sy) {
  return [cam.x + sx / cam.zoom, cam.y + sy / cam.zoom];
}

export function worldToScreen(cam, wx, wy) {
  return [(wx - cam.x) * cam.zoom, (wy - cam.y) * cam.zoom];
}

/** Keep the map on the screen: never scroll more than half a screen past its edge. */
export function clampCamera(cam) {
  cam.zoom = Math.max(minZoom(cam), Math.min(MAX_ZOOM, cam.zoom));
  const vw = cam.w / cam.zoom, vh = cam.h / cam.zoom;
  const clampAxis = (pos, view, world) => {
    if (view >= world) return (world - view) / 2; // the whole axis fits: centre it
    return Math.max(-view * 0.25, Math.min(world - view * 0.75, pos));
  };
  cam.x = clampAxis(cam.x, vw, WORLD.w);
  cam.y = clampAxis(cam.y, vh, WORLD.h);
  return cam;
}

/** Zoom by `factor`, keeping the world point under the screen point (sx, sy) where it is. */
export function zoomAt(cam, sx, sy, factor, clamp = false) {
  const [wx, wy] = screenToWorld(cam, sx, sy);
  let z = cam.zoom * factor;
  if (clamp) z = Math.max(minZoom(cam), Math.min(MAX_ZOOM, z));
  cam.zoom = z;
  cam.x = wx - sx / z;
  cam.y = wy - sy / z;
  if (clamp) clampCamera(cam);
  return cam;
}

export function centreOn(cam, wx, wy, zoom = cam.zoom) {
  cam.zoom = zoom;
  cam.x = wx - cam.w / (2 * zoom);
  cam.y = wy - cam.h / (2 * zoom);
  return clampCamera(cam);
}

/** Show a box of the world ({minX,minY,maxX,maxY}) with some air around it. */
export function fitBox(cam, box, pad = 0.25, maxZoom = 3.2) {
  const bw = Math.max(40, box.maxX - box.minX), bh = Math.max(40, box.maxY - box.minY);
  const z = Math.min(cam.w / (bw * (1 + pad * 2)), cam.h / (bh * (1 + pad * 2)), maxZoom);
  return centreOn(cam, (box.minX + box.maxX) / 2, (box.minY + box.maxY) / 2, Math.max(minZoom(cam), z));
}

export function fitWorld(cam) {
  return centreOn(cam, WORLD.w / 2, WORLD.h / 2, fitZoom(cam));
}
