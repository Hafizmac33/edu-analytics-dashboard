/*
 * EduAtlas — mobile sidebar behaviour.
 *
 * Event delegation on document so listeners survive Dash re-renders:
 *   - burger button toggles the sidebar
 *   - tapping the overlay or a nav link closes it
 */
document.addEventListener('click', function (event) {
  var sidebar = document.getElementById('sidebar');
  var overlay = document.getElementById('sidebar-overlay');
  if (!sidebar || !overlay) return;

  var close = function () {
    sidebar.classList.remove('open');
    overlay.classList.remove('visible');
  };

  if (event.target.closest('#btn-sidebar-toggle')) {
    sidebar.classList.toggle('open');
    overlay.classList.toggle('visible', sidebar.classList.contains('open'));
  } else if (event.target.id === 'sidebar-overlay') {
    close();
  } else if (event.target.closest('.side-link') && sidebar.classList.contains('open')) {
    close();
  }
});
