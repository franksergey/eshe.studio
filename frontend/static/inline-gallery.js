/*
 * Adapted from Intuition Design System, js/promo-block.js.
 * Copyright (c) 2025, Intuition Team. MIT License.
 */
const galleries = document.querySelectorAll('.inline-gallery');

for (const gallery of galleries) {
  const frames = Array.from(gallery.children).filter(
    (element) => element.tagName === 'IMG' || element.tagName === 'P',
  );

  if (frames.length < 2) continue;

  gallery.addEventListener(
    'pointermove',
    (event) => {
      const x = Math.max(
        0,
        Math.min(1, event.offsetX / gallery.clientWidth),
      );
      const index = Math.min(
        Math.trunc(x * frames.length),
        frames.length - 1,
      );

      gallery.style.setProperty('--x', x);
      gallery.style.setProperty('--index', index + 1);
      gallery.style.setProperty('--count', frames.length);

      frames.forEach((frame, frameIndex) => {
        frame.style.visibility = frameIndex === index ? 'visible' : 'hidden';
      });
    },
    true,
  );
}
