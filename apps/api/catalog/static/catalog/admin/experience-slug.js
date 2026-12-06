/* Автогенерация слага впечатления: «название (EN)» + слаг города.
 *
 * Штатный `prepopulated_fields` не подходит: Django читает `value`
 * полей-источников, а у селекта города это UUID. Слаг города приезжает
 * в `data-slug` на `<option>` (виджет `CitySlugSelect` в catalog/admin.py).
 *
 * Поведение повторяет админское: слаг подставляется только для нового
 * впечатления (при загрузке поле пустое) и перестаёт обновляться, как
 * только оператор правит его руками.
 */
(function () {
  'use strict';

  // Experience.slug — SlugField без явного max_length, то есть 50.
  var MAX_LENGTH = 50;

  function init() {
    var slugField = document.getElementById('id_slug');
    var titleField = document.getElementById('id_title_en');
    if (!slugField || !titleField) {
      return;
    }
    // Заполненный слаг не трогаем: у существующего впечатления он уже в URL.
    if (slugField.value.trim()) {
      return;
    }

    var citySelect = document.getElementById('id_city');
    var editedByHand = false;

    slugField.addEventListener('input', function () {
      editedByHand = true;
    });

    function citySlug() {
      if (!citySelect) {
        return '';
      }
      var option = citySelect.options[citySelect.selectedIndex];
      return (option && option.getAttribute('data-slug')) || '';
    }

    function update() {
      if (editedByHand) {
        return;
      }
      var title = titleField.value.trim();
      if (!title) {
        slugField.value = '';
        return;
      }
      var suffix = citySlug();
      var limit = suffix ? Math.max(MAX_LENGTH - suffix.length - 1, 1) : MAX_LENGTH;
      var base = window.URLify(title, limit);
      slugField.value = suffix && base ? base + '-' + suffix : base;
    }

    titleField.addEventListener('input', update);
    if (citySelect) {
      citySelect.addEventListener('change', update);
    }
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
