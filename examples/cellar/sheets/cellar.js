// The only script there is, and all works without it: choosing a grain or an order presses the button.
const form = document.querySelector('.find');
for (const select of form.querySelectorAll('select')) {
  select.addEventListener('change', () => {
    sessionStorage.setItem('chosen', select.name);
    form.requestSubmit();
  });
}
// The keyboard goes on where it was.
const chosen = sessionStorage.getItem('chosen');
sessionStorage.removeItem('chosen');
if (chosen) form.elements[chosen]?.focus({ preventScroll: true });
