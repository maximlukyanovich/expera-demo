const sharedRules = {
  // 💡 Best practices
  // Отключаем базовое правило, чтобы использовать правило из @typescript-eslint
  'no-unused-vars': 'off',

  // Используем правило из @typescript-eslint для проверки неиспользуемых переменных
  '@typescript-eslint/no-unused-vars': [
    'error',
    {
      vars: 'all', // Проверять все переменные
      args: 'all', // Проверять все аргументы функций
      argsIgnorePattern: '^_', // Игнорировать аргументы, начинающиеся с _
      caughtErrors: 'all', // Проверять все пойманные ошибки
    },
  ],
  eqeqeq: ['warn', 'always'], // Требовать строгое сравнение (=== и !== вместо == и !=)
  'no-shadow': 'error', // Запретить затенение переменных
  'no-var': 'warn', // Запретить использование var
  'prefer-const': [
    'error',
    {
      destructuring: 'all',
      ignoreReadBeforeAssign: true,
    },
  ],

  // 📦 Import rules
  'import/no-duplicates': 'error', // Запретить дублирующие импорты одного и того же модуля
  'import/order': [
    'error',
    {
      groups: ['builtin', 'external', 'internal', 'parent', 'sibling', 'index'], // Группировать импорты по категориям
      'newlines-between': 'always', // Добавлять пустую строку между группами импортов
    },
  ],

  // 🧼 Style rules
  indent: ['error', 2, { SwitchCase: 1 }], // Отступ 2 пробела, case внутри switch — с отступом
  'no-trailing-spaces': 'error', // Удалять пробелы в конце строк
  'no-multi-spaces': 'error', // Запретить множественные пробелы
  'space-in-parens': ['error', 'never'], // Не использовать пробелы внутри круглых скобок
  'array-bracket-spacing': ['error', 'never'], // Не использовать пробелы внутри квадратных скобок
  'object-curly-spacing': ['error', 'always'], // Требовать пробелы внутри фигурных скобок объектов
  'computed-property-spacing': ['error', 'never'], // Не использовать пробелы вокруг выражений в скобках (obj[ key ])
  'key-spacing': ['error', { beforeColon: false, afterColon: true }], // Пробел после двоеточия в объектах, но не перед
  'comma-spacing': ['error', { before: false, after: true }], // Пробел после запятой, но не перед
  'block-spacing': ['error', 'always'], // Пробел внутри блоков
  'brace-style': ['error', '1tbs'], // One true brace style
  semi: ['error', 'never'], // Не использовать точки с запятой
  quotes: ['error', 'single'], // Использовать одинарные кавычки

  // 📏 Line breaks
  'array-bracket-newline': ['error', { multiline: true, minItems: 2 }],
  'array-element-newline': ['error', { multiline: true, minItems: 2 }],
  'object-curly-newline': [
    'error',
    {
      ObjectExpression: { multiline: true, minProperties: 2, consistent: true },
      ObjectPattern: { multiline: true, minProperties: 2, consistent: true },
      ImportDeclaration: { multiline: true, minProperties: 2, consistent: true },
      ExportDeclaration: { multiline: true, minProperties: 2, consistent: true },
    },
  ],
  'object-property-newline': ['error', { allowAllPropertiesOnSameLine: false }],
  'function-paren-newline': ['error', 'multiline-arguments'],
  'function-call-argument-newline': ['error', 'consistent'],
}

/**
 * Общий кусок конфига для подключения в приложениях.
 *
 * @type {import('eslint').Linter.Config[]}
 */
export const config = [
  {
    files: ['**/src/**/*.{js,jsx,ts,tsx}'],
    rules: sharedRules,
  },
  {
    ignores: ['dist/**'],
  },
]
