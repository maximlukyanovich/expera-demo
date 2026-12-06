#!/usr/bin/env node

import { readFileSync } from 'fs';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

const __filename = fileURLToPath(import.meta.url);
const __dirname = dirname(__filename);

const messagesDir = join(__dirname, '..', 'messages');

// Рекурсивно получаем все ключи из объекта
function getAllKeys(obj, prefix = '') {
  let keys = [];
  for (const key in obj) {
    const fullKey = prefix ? `${prefix}.${key}` : key;
    if (typeof obj[key] === 'object' && obj[key] !== null && !Array.isArray(obj[key])) {
      keys = keys.concat(getAllKeys(obj[key], fullKey));
    } else {
      keys.push(fullKey);
    }
  }
  return keys;
}

// Читаем файлы переводов
const ru = JSON.parse(readFileSync(join(messagesDir, 'ru.json'), 'utf-8'));
const en = JSON.parse(readFileSync(join(messagesDir, 'en.json'), 'utf-8'));
const ka = JSON.parse(readFileSync(join(messagesDir, 'ka.json'), 'utf-8'));

const ruKeys = new Set(getAllKeys(ru));
const enKeys = new Set(getAllKeys(en));
const kaKeys = new Set(getAllKeys(ka));

console.log('\n=== СТАТИСТИКА ===');
console.log(`Русский (ru.json): ${ruKeys.size} ключей`);
console.log(`Английский (en.json): ${enKeys.size} ключей`);
console.log(`Грузинский (ka.json): ${kaKeys.size} ключей`);

// Проверяем отсутствующие ключи в грузинском
console.log('\n=== ОТСУТСТВУЮТ В ГРУЗИНСКОМ (ka.json) ===');
const missingInKa = [...ruKeys].filter(k => !kaKeys.has(k)).sort();
if (missingInKa.length > 0) {
  console.log(`\nНайдено ${missingInKa.length} отсутствующих ключей:\n`);
  missingInKa.forEach(k => console.log(`  ❌ ${k}`));
} else {
  console.log('  ✅ Все ключи присутствуют!');
}

// Проверяем лишние ключи в грузинском
console.log('\n=== ЛИШНИЕ В ГРУЗИНСКОМ (не в ru.json) ===');
const extraInKa = [...kaKeys].filter(k => !ruKeys.has(k)).sort();
if (extraInKa.length > 0) {
  console.log(`\nНайдено ${extraInKa.length} лишних ключей:\n`);
  extraInKa.forEach(k => console.log(`  ➕ ${k}`));
} else {
  console.log('  ✅ Нет лишних ключей!');
}

// Проверяем отсутствующие ключи в английском (для полноты)
console.log('\n=== ОТСУТСТВУЮТ В АНГЛИЙСКОМ (en.json) ===');
const missingInEn = [...ruKeys].filter(k => !enKeys.has(k)).sort();
if (missingInEn.length > 0) {
  console.log(`\nНайдено ${missingInEn.length} отсутствующих ключей:\n`);
  missingInEn.forEach(k => console.log(`  ❌ ${k}`));
} else {
  console.log('  ✅ Все ключи присутствуют!');
}

// Итоговый статус
console.log('\n=== ИТОГО ===');
const kaStatus = missingInKa.length === 0 && extraInKa.length === 0 ? '✅ Идеально!' : '⚠️  Требует исправлений';
const enStatus = missingInEn.length === 0 ? '✅ OK' : '⚠️  Требует исправлений';

console.log(`Грузинский: ${kaStatus}`);
console.log(`Английский: ${enStatus}`);
console.log('');

process.exit(missingInKa.length > 0 || extraInKa.length > 0 ? 1 : 0);
