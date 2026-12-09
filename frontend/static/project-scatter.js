(() => {
  const grid = document.querySelector('.project-grid');
  if (!grid) return;

  const mobile = window.matchMedia('(max-width: 768px)');

  function layoutProjects() {
    const projects = [...grid.children];

    if (mobile.matches) {
      grid.style.height = 'auto';
      projects.forEach((project) => {
        project.style.width = '';
        project.style.left = '';
        project.style.top = '';
      });
      return;
    }

    const width = grid.clientWidth;
    if (!width) return;

    const gap = Number.parseFloat(
      getComputedStyle(grid).getPropertyValue('--project-layout-gap'),
    ) || 32;
    const boxes = [];
    let previousTop = 0;
    let maxBottom = 0;

    for (const [projectIndex, project] of projects.entries()) {
      const photo = project.querySelector(':scope > img, :scope > .inline-gallery');
      if (photo) project.style.width = `${photo.getBoundingClientRect().width}px`;
      const box = project.getBoundingClientRect();
      const itemWidth = box.width;
      const itemHeight = box.height;
      const maxLeft = Math.max(0, width - itemWidth);
      const isSmall = project.classList.contains('small');
      const placedNormalProjects = boxes.filter((placed) => !placed.isSmall);
      let position = null;

      // Keep HTML order from top to bottom, while varying the horizontal
      // position. The first three projects use shorter vertical steps to stay
      // near the top of the composition.
      for (let attempt = 0; attempt < 1600; attempt += 1) {
        const left = Math.random() * maxLeft;
        const verticalStep = projectIndex < 3
          ? Math.max(itemHeight * 0.18, gap)
          : Math.max(itemHeight * 0.9, gap);
        const top = previousTop + Math.random() * verticalStep;
        const candidate = {
          left,
          top,
          right: left + itemWidth,
          bottom: top + itemHeight,
          isSmall,
        };
        const clear = boxes.every((placed) => {
          const overlaps = candidate.left < placed.right + gap
            && candidate.right + gap > placed.left
            && candidate.top < placed.bottom + gap
            && candidate.bottom + gap > placed.top;
          if (overlaps) return false;

          // Reject very tight clusters most of the time, but allow occasional
          // close pairs so the composition does not look evenly spaced.
          const dx = Math.max(placed.left - candidate.right, candidate.left - placed.right, 0);
          const dy = Math.max(placed.top - candidate.bottom, candidate.top - placed.bottom, 0);
          return Math.hypot(dx, dy) >= gap * 1.8 || Math.random() < 0.16;
        });

        const smallCardRadius = width * 0.4;
        const closeToNormal = !isSmall || placedNormalProjects.length === 0
          || placedNormalProjects.some((placed) => {
            const candidateCenterX = candidate.left + itemWidth / 2;
            const candidateCenterY = candidate.top + itemHeight / 2;
            const placedCenterX = (placed.left + placed.right) / 2;
            const placedCenterY = (placed.top + placed.bottom) / 2;
            const centerDistance = Math.hypot(
              candidateCenterX - placedCenterX,
              candidateCenterY - placedCenterY,
            );
            return centerDistance >= gap * 2.5
              && centerDistance <= smallCardRadius;
          });

        if (clear && closeToNormal) {
          position = candidate;
          break;
        }
      }

      // If the current band is crowded, continue lower on the page.
      if (!position) {
        const top = Math.max(previousTop, maxBottom + gap);
        const left = Math.random() * maxLeft;
        position = {
          left,
          top,
          right: left + itemWidth,
          bottom: top + itemHeight,
          isSmall,
        };
      }

      project.style.left = `${position.left}px`;
      project.style.top = `${position.top}px`;
      boxes.push(position);
      previousTop = position.top;
      maxBottom = Math.max(maxBottom, position.bottom);
    }

    grid.style.height = `${maxBottom + gap}px`;
  }

  let resizeFrame;
  const scheduleLayout = () => {
    cancelAnimationFrame(resizeFrame);
    resizeFrame = requestAnimationFrame(layoutProjects);
  };

  window.addEventListener('resize', scheduleLayout);
  mobile.addEventListener('change', scheduleLayout);

  if (document.fonts?.ready) {
    document.fonts.ready.then(scheduleLayout);
  }
  window.addEventListener('load', scheduleLayout, { once: true });
  scheduleLayout();
})();
