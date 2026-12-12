/// <reference types="node" />
/**
 * The layer rules from the Frontend architecture ADR, checked on every import. A component
 * that reaches for an adapter, or domain code that imports React, fails here.
 */
import { readdirSync, readFileSync, statSync } from 'node:fs'
import { dirname, join, relative, resolve, sep } from 'node:path'
import { describe, expect, it } from 'vitest'

const SRC = import.meta.dirname

type Layer = 'domain' | 'ports' | 'adapters' | 'hooks' | 'ui' | 'app'

/** Which other layers each layer may import. */
const LAYERS: Record<Layer, readonly Layer[]> = {
  domain: [],
  ports: ['domain'],
  adapters: ['domain', 'ports'],
  hooks: ['domain', 'ports'],
  ui: ['domain', 'hooks'],
  app: ['domain', 'ports', 'adapters', 'hooks', 'ui'],
}

/** Which packages each layer may import (a name, or a scope ending in '/'). */
const PACKAGES: Record<Layer, readonly string[] | 'any'> = {
  domain: [],
  ports: [],
  adapters: ['zod'],
  hooks: ['react', '@tanstack/react-query'],
  ui: ['react', 'react-dom', 'react-router', 'motion', '@radix-ui/'],
  app: 'any',
}

function sourceFiles(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const path = join(dir, name)
    if (statSync(path).isDirectory()) return sourceFiles(path)
    const isSource = /\.tsx?$/.test(name) && !/\.test\.tsx?$/.test(name)
    return isSource ? [path] : []
  })
}

function layerOf(path: string): Layer | 'test' | undefined {
  const top = relative(SRC, path).split(sep)[0]
  if (top === 'test') return 'test'
  return top in LAYERS ? (top as Layer) : undefined
}

function importsOf(path: string): string[] {
  const code = readFileSync(path, 'utf8')
  return [...code.matchAll(/^\s*(?:import|export)\s[^'"]*?from\s+['"]([^'"]+)['"]/gm)].map(
    (match) => match[1],
  )
}

function packageAllowed(allowed: readonly string[] | 'any', specifier: string): boolean {
  if (allowed === 'any') return true
  return allowed.some((name) =>
    name.endsWith('/') ? specifier.startsWith(name) : specifier === name || specifier.startsWith(`${name}/`),
  )
}

const files = sourceFiles(SRC).filter((path) => layerOf(path) !== 'test')

describe('layer rules', () => {
  it('finds the source files', () => {
    expect(files.length).toBeGreaterThan(10)
  })

  it.each(files.map((path) => [relative(SRC, path), path]))('%s respects its layer', (_, path) => {
    const layer = layerOf(path)
    expect(layer, 'every source file lives in a layer folder').toBeDefined()
    const own = layer as Layer
    for (const specifier of importsOf(path)) {
      if (specifier.startsWith('.')) {
        const target = layerOf(resolve(dirname(path), specifier))
        if (target === own) continue
        expect(LAYERS[own], `${own} may not import ${target}: ${specifier}`).toContain(target)
      } else {
        expect(
          packageAllowed(PACKAGES[own], specifier),
          `${own} may not import the package ${specifier}`,
        ).toBe(true)
      }
    }
  })
})
