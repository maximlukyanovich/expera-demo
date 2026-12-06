/**
 * Превью обложки, когда обложка не задана.
 *
 * На витрину в этом случае уходит первое фото галереи — и кадрируется оно
 * **своим** выравниванием, а не выравниванием услуги (см. `get_experience_cover`
 * в `catalog/utils.py`). Раньше превью обложки об этом не знало: сервер считал
 * картинку один раз при отрисовке страницы, и любая правка галереи — замена
 * файла, добавление, удаление, перестановка — оставляла на экране прошлый кадр,
 * а ручка выравнивания вообще ни на что не влияла.
 *
 * Поэтому фолбэк живёт здесь, на клиенте: он видит несохранённые изменения.
 * Виджет обложки переводится в режим наследования — показывает то же, что уйдёт
 * на витрину, и явно сообщает, что его собственное число сейчас не работает.
 *
 * Логика намеренно отдельным файлом: сам виджет универсален и рендерится в каждой
 * строке галереи, где «посмотри в медиа-инлайн» бессмысленно. Связка «обложка ↔
 * галерея» — особенность формы услуги.
 */
(function () {
  'use strict';

  var NOTE_WITH_PHOTO = 'Обложка не задана: на витрину уйдёт первое фото галереи '
    + 'с его собственным выравниванием — настройте кадр в строке этого фото.';
  var NOTE_WITHOUT_PHOTO = 'Обложка не задана, и в галерее нет фото — на витрине будет заглушка.';

  function api() {
    return window.ExperienceAdminImagePosition || null;
  }

  function coverWidget() {
    return document.querySelector('[data-image-position][data-source-field="cover_image"]');
  }

  function galleryRows() {
    var widget = document.querySelector('[data-image-position][data-source-field="file"]');
    if (!widget) return [];

    var tbody = widget.closest('tbody');
    if (!tbody) return [];

    return Array.prototype.filter.call(
      tbody.querySelectorAll('tr.form-row'),
      function (row) {
        if (row.classList.contains('empty-form')) return false;
        var remove = row.querySelector('input[type="checkbox"][name$="-DELETE"]');
        return !(remove && remove.checked);
      }
    );
  }

  /** Первое фото галереи в текущем порядке строк — то же, что возьмёт витрина. */
  function firstGalleryPhoto() {
    var bridge = api();
    if (!bridge) return null;

    var rows = galleryRows();
    for (var i = 0; i < rows.length; i += 1) {
      var type = rows[i].querySelector('select[name$="-media_type"]');
      if (type && type.value !== 'photo') continue;

      var widget = rows[i].querySelector('[data-image-position][data-source-field="file"]');
      if (!widget) continue;

      var source = bridge.currentSource(widget);
      if (source.url) return source;
    }
    return null;
  }

  /** Есть ли у услуги собственная обложка — файл или устаревшая ссылка. */
  function hasOwnCover(cover) {
    var input = document.getElementById('id_cover_image');
    if (input && input.files && input.files[0]) return true;

    var clearFile = document.getElementById('cover_image-clear_id');
    var hasSavedFile = Boolean(document.querySelector('.field-cover_image a[href]'));
    if (hasSavedFile && !(clearFile && clearFile.checked)) return true;

    var clearLegacy = document.getElementById('id_clear_cover_image_url');
    var legacyUrl = (cover.dataset.currentUrl || '').trim();
    return Boolean(legacyUrl) && !(clearLegacy && clearLegacy.checked);
  }

  function sync() {
    var bridge = api();
    var cover = coverWidget();
    if (!bridge || !cover) return;

    if (hasOwnCover(cover)) {
      bridge.setOverride(cover, null);
      return;
    }

    var photo = firstGalleryPhoto();
    bridge.setOverride(cover, {
      url: photo ? photo.url : '',
      positionY: photo ? photo.positionY : 50,
      note: photo ? NOTE_WITH_PHOTO : NOTE_WITHOUT_PHOTO,
    });
  }

  var pending = null;
  function scheduleSync() {
    // Серия событий (выбор файла тянет за собой input и change) схлопывается в один проход.
    if (pending) return;
    pending = window.setTimeout(function () {
      pending = null;
      sync();
    }, 0);
  }

  function watchGalleryOrder() {
    var widget = document.querySelector('[data-image-position][data-source-field="file"]');
    var tbody = widget && widget.closest('tbody');
    if (!tbody || typeof MutationObserver === 'undefined') return;

    // Перестановку строк делает библиотека сортировки, колбэков наружу она не даёт —
    // поэтому следим за самим списком.
    new MutationObserver(scheduleSync).observe(tbody, { childList: true });
  }

  function init() {
    if (!coverWidget()) return;

    document.addEventListener('change', scheduleSync);
    document.addEventListener('input', scheduleSync);
    document.addEventListener('formset:added', scheduleSync);
    document.addEventListener('formset:removed', scheduleSync);

    watchGalleryOrder();
    scheduleSync();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
