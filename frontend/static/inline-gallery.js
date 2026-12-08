/*
 * Adapted from Intuition Design System, js/promo-block.js.
 * Copyright (c) 2025, Intuition Team. MIT License.
 */
const galleries = document.querySelectorAll('.inline-gallery');

for (const gallery of galleries) {
  const images = Array.from(gallery.children).filter(
    (element) => element.tagName === 'IMG',
  );

  if (images.length < 2) continue;

  gallery.addEventListener(
    'pointermove',
    (event) => {
      const x = Math.max(
        0,
        Math.min(1, event.offsetX / gallery.clientWidth),
      );
      const index = Math.min(
        Math.trunc(x * images.length),
        images.length - 1,
      );

      gallery.style.setProperty('--x', x);
      gallery.style.setProperty('--index', index + 1);
      gallery.style.setProperty('--count', images.length);

      images.forEach((image, imageIndex) => {
        image.style.visibility = imageIndex === index ? 'visible' : 'hidden';
      });
    },
    true,
  );
}
