// Mobile nav toggle
const navToggle = document.getElementById('navToggle');
const navLinks = document.querySelector('.nav-links');
if (navToggle && navLinks) {
  navToggle.addEventListener('click', () => {
    navLinks.classList.toggle('open');
  });
  document.addEventListener('click', (e) => {
    if (!navToggle.contains(e.target) && !navLinks.contains(e.target)) {
      navLinks.classList.remove('open');
    }
  });
}

// Auto-dismiss flash messages
setTimeout(() => {
  document.querySelectorAll('.flash').forEach(el => {
    el.style.transition = 'opacity 0.5s';
    el.style.opacity = '0';
    setTimeout(() => el.remove(), 500);
  });
}, 4000);

// Image URL preview in admin product form
const imgUrlInput = document.querySelector('input[name="image_url"]');
if (imgUrlInput) {
  imgUrlInput.addEventListener('blur', () => {
    const url = imgUrlInput.value.trim();
    let preview = document.querySelector('.img-preview');
    if (url) {
      if (!preview) {
        preview = document.createElement('img');
        preview.className = 'img-preview';
        imgUrlInput.after(preview);
      }
      preview.src = url;
    } else if (preview) {
      preview.remove();
    }
  });
}

// Highlight active category radio
document.querySelectorAll('.cat-filter input').forEach(radio => {
  radio.addEventListener('change', () => {
    document.querySelectorAll('.cat-filter').forEach(l => l.classList.remove('active'));
    if (radio.checked) radio.closest('.cat-filter').classList.add('active');
  });
});
