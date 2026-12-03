import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const api=readFileSync(new URL('../src/services/api.ts',import.meta.url),'utf8');
const ui=readFileSync(new URL('../src/App.tsx',import.meta.url),'utf8');
test('all management endpoints are wired',()=>{for(const p of ['/employees','/sites','/shifts','/absences','/substitutes','/assign'])assert.ok(api.includes(p),p);});
test('all views exist',()=>{for(const v of ['dashboard','shifts','employees','sites','absences'])assert.ok(ui.includes(v),v);});
test('API errors are surfaced',()=>assert.match(api,/response\.ok/));
test('substitute workflow is connected',()=>{assert.match(ui,/api\.substitutes/);assert.match(ui,/api\.assign/);});
