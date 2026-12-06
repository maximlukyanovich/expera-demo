/**
 * Живое превью вертикального выравнивания кадрирования.
 *
 * Число 0…100 — те же координаты, что у CSS `object-position`. Подобрать его
 * вслепую невозможно: у сертификата кадр 210:85, у карточки каталога 16:10, и
 * одна и та же цифра там выглядит совершенно по-разному. Поэтому рисуем рамки
 * реальных пропорций и перекраиваем их прямо при вводе, до сохранения.
 *
 * Селектор пресетов живёт в разметке виджета и намеренно не имеет `name`: в POST
 * уходит только число. Так один виджет работает и в обычной форме, и в табличном
 * инлайне медиа, где отдельное поле формы стоило бы лишней колонки.
 *
 * Со «своим» файловым полем виджет связан **по имени поля внутри своей строки**,
 * а не по id. Раньше id вычислялся на сервере и клался в `data`-атрибут, но
 * Django при клонировании строки инлайна переписывает только `for`, `id` и
 * `name`: в клоне атрибут оставался с `__prefix__`, и у добавленных строк превью
 * не работало вовсе. Положение в DOM переживает и клонирование, и переиндексацию
 * после удаления, и перестановку строк библиотекой сортировки.
 *
 * Источник картинки, по убыванию свежести: только что выбранный файл → уже
 * сохранённый файл (ссылка «На данный момент» от AdminFileWidget) → подсказка
 * сервера в `data-current-url` (устаревшая обложка-ссылка) → заглушка. Поверх
 * всего этого владелец формы может навязать свой источник — см. `setOverride`.
 */
(function () {
  'use strict';

  var PRESETS = ['0', '50', '100'];
  var DEFAULT_POSITION = 50;

  // Флаг инициализации держим здесь, а не в `dataset`: пустая строка инлайна
  // клонируется целиком (`cloneNode`), и атрибут переехал бы в клон — новая
  // строка считалась бы уже готовой и оставалась без превью.
  var initialized = new WeakSet();
  // Навязанный источник (режим наследования у обложки) — тоже вне разметки.
  var overrides = new WeakMap();
  var objectUrls = new WeakMap();

  function parseAspects(root) {
    try {
      return JSON.parse(root.dataset.aspects || '[]');
    } catch (error) {
      return [];
    }
  }

  /**
   * Файловое поле этого виджета.
   *
   * Ищем внутри своей строки инлайна, а для обычной формы — внутри fieldset'а.
   * Индекс формы в поиске не участвует, поэтому клонирование не мешает.
   */
  function sourceInput(root) {
    var field = root.dataset.sourceField;
    if (!field) return null;

    var scope = root.closest('tr.form-row') || root.closest('fieldset') || document;
    var inputs = scope.querySelectorAll('input[type="file"]');
    for (var i = 0; i < inputs.length; i += 1) {
      var name = inputs[i].getAttribute('name') || '';
      if (name === field || name.slice(-(field.length + 1)) === '-' + field) {
        return inputs[i];
      }
    }
    return null;
  }

  /** Виджет, которому принадлежит это файловое поле (обратное направление). */
  function ownerOf(input) {
    var scope = input.closest('tr.form-row') || input.closest('fieldset') || document;
    var roots = scope.querySelectorAll('[data-image-position]');
    for (var i = 0; i < roots.length; i += 1) {
      if (sourceInput(roots[i]) === input) return roots[i];
    }
    return null;
  }

  /**
   * Ссылка на сохранённый файл.
   *
   * У AdminFileWidget она лежит рядом с полем: в обычной форме — в той же
   * строке `.form-row`, в инлайне — в ячейке таблицы.
   */
  function savedFileUrl(root) {
    var input = sourceInput(root);
    if (!input) return '';

    var scope = input.closest('td') || input.closest('.form-row') || input.parentNode;
    if (!scope) return '';

    var link = scope.querySelector('a[href]');
    return link ? link.getAttribute('href') : '';
  }

  /** Отмечена ли галочка «Очистить» у файлового поля этого виджета. */
  function isCleared(root) {
    var input = sourceInput(root);
    if (!input) return false;

    var scope = input.closest('td') || input.closest('.form-row');
    if (!scope) return false;

    var clear = scope.querySelector('input[type="checkbox"][name$="-clear"]');
    return Boolean(clear && clear.checked);
  }

  function readValue(root) {
    var input = root.querySelector('[data-role="value"]');
    if (!input) return DEFAULT_POSITION;

    var parsed = parseInt(input.value, 10);
    if (isNaN(parsed)) return DEFAULT_POSITION;
    return Math.min(100, Math.max(0, parsed));
  }

  function buildPreviews(root) {
    var container = root.querySelector('[data-role="previews"]');
    if (!container) return;

    container.innerHTML = '';
    parseAspects(root).forEach(function (aspect) {
      var frame = document.createElement('div');
      frame.className = 'image-position__frame';

      var box = document.createElement('div');
      box.className = 'image-position__box';
      box.style.width = aspect.width + 'px';
      // Считаем высоту сами: `aspect-ratio` в старых админских темах ещё не везде.
      box.style.height = Math.round(aspect.width * aspect.ratio) + 'px';

      var image = document.createElement('img');
      image.alt = '';
      image.setAttribute('data-role', 'preview-image');
      box.appendChild(image);

      var empty = document.createElement('div');
      empty.className = 'image-position__empty';
      empty.setAttribute('data-role', 'preview-empty');
      empty.textContent = root.dataset.placeholder || 'Выберите файл';
      box.appendChild(empty);

      var caption = document.createElement('div');
      caption.className = 'image-position__caption';
      caption.textContent = aspect.label;

      frame.appendChild(box);
      frame.appendChild(caption);
      container.appendChild(frame);
    });
  }

  /** Собственный источник виджета, без учёта навязанного. */
  function ownSource(root) {
    var input = sourceInput(root);
    var chosen = input && input.files && input.files[0];

    if (chosen) {
      // Для одного и того же файла возвращаем один и тот же URL. Иначе каждый
      // повторный опрос (а связка с обложкой опрашивает строки галереи) отзывал
      // бы ссылку, уже проставленную в `src`, и картинка исчезала с экрана.
      var cached = objectUrls.get(root);
      if (cached && cached.file === chosen) {
        return cached.url;
      }
      if (cached) URL.revokeObjectURL(cached.url);

      var url = URL.createObjectURL(chosen);
      objectUrls.set(root, { file: chosen, url: url });
      return url;
    }

    if (isCleared(root)) return '';

    return savedFileUrl(root) || (root.dataset.currentUrl || '');
  }

  function render(root) {
    var override = overrides.get(root) || null;
    var url = override ? override.url : ownSource(root);
    var position = override ? override.positionY : readValue(root);

    root.querySelectorAll('[data-role="preview-image"]').forEach(function (image) {
      if (url) {
        image.src = url;
        image.style.display = '';
        image.style.objectPosition = '50% ' + position + '%';
      } else {
        image.removeAttribute('src');
        image.style.display = 'none';
      }
    });

    root.querySelectorAll('[data-role="preview-empty"]').forEach(function (empty) {
      empty.style.display = url ? 'none' : '';
    });

    var input = root.querySelector('[data-role="value"]');
    var preset = root.querySelector('[data-role="preset"]');
    var note = root.querySelector('[data-role="note"]');

    // В режиме наследования собственное число ни на что не влияет — показываем
    // это явно. Именно `readonly`, а не `disabled`: отключённое поле не уходит
    // в POST, а оно обязательное.
    if (input) {
      input.readOnly = Boolean(override);
      input.classList.toggle('image-position__value--muted', Boolean(override));
    }
    if (preset) {
      preset.disabled = Boolean(override);
      var asText = String(position);
      preset.value = PRESETS.indexOf(asText) === -1 ? '' : asText;
    }
    if (note) {
      note.textContent = override ? override.note || '' : '';
      note.hidden = !override || !override.note;
    }
  }

  function initIn(scope) {
    if (!scope || !scope.querySelectorAll) return;

    var roots = scope.querySelectorAll('[data-image-position]');
    Array.prototype.forEach.call(roots, function (root) {
      if (initialized.has(root)) return;
      initialized.add(root);

      buildPreviews(root);
      render(root);
    });
  }

  function onFormInput(event) {
    var target = event.target;
    if (!target || !target.closest) return;

    var root = target.closest('[data-image-position]');

    if (root && (target.matches('[data-role="value"]') || target.matches('[data-role="preset"]'))) {
      if (target.matches('[data-role="preset"]')) {
        if (target.value === '') return;
        var input = root.querySelector('[data-role="value"]');
        if (input) input.value = target.value;
      }
      render(root);
      return;
    }

    // Файл и галочка «Очистить» лежат вне виджета — ищем владельца по строке.
    if (target.type === 'file') {
      var owner = ownerOf(target);
      if (owner) render(owner);
      return;
    }

    if (target.type === 'checkbox' && (target.getAttribute('name') || '').slice(-6) === '-clear') {
      var scope = target.closest('tr.form-row') || target.closest('fieldset');
      if (!scope) return;
      scope.querySelectorAll('[data-image-position]').forEach(render);
    }
  }

  function init() {
    initIn(document);

    // Делегируем: строки инлайна добавляются уже после загрузки.
    document.addEventListener('input', onFormInput);
    document.addEventListener('change', onFormInput);

    // В Django 4.2 это нативный CustomEvent с bubbles: true — jQuery не нужен.
    document.addEventListener('formset:added', function (event) {
      initIn(event.target);
    });
  }

  // Форма услуги подмешивает сюда связку «обложка ↔ галерея»: там нужно знать,
  // что показывает строка медиа, и уметь навязать этот источник обложке.
  window.ExperienceAdminImagePosition = {
    init: initIn,
    refresh: render,
    currentSource: function (root) {
      return {
        url: ownSource(root),
        positionY: readValue(root),
      };
    },
    setOverride: function (root, override) {
      if (override) {
        overrides.set(root, override);
      } else {
        overrides.delete(root);
      }
      render(root);
    },
  };

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
