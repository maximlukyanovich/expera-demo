import path from 'node:path'

import type { NextConfig } from 'next'

import withBundleAnalyzer from '@next/bundle-analyzer'
import createNextIntlPlugin from 'next-intl/plugin'

const withNextIntl = createNextIntlPlugin('./src/i18n/request.ts')
const withAnalyzer = withBundleAnalyzer({
  enabled: process.env.ANALYZE === 'true',
  openAnalyzer: false,
})

type ApiRemotePattern = NonNullable<NonNullable<NextConfig['images']>['remotePatterns']>[number]

function buildApiImagePatterns(): NonNullable<NonNullable<NextConfig['images']>['remotePatterns']> {
	const rawUrls = [
		process.env.API_BASE_URL,
		process.env.NEXT_PUBLIC_API_BASE_URL,
	]
		.filter((value): value is string => Boolean(value))

	const patterns: NonNullable<NonNullable<NextConfig['images']>['remotePatterns']> = []

	rawUrls.forEach((rawUrl) => {
		try {
			const url = new URL(rawUrl)
			const protocol = url.protocol.replace(':', '')
			if (protocol !== 'http' && protocol !== 'https') {
				return
			}

			const pattern: ApiRemotePattern = {
				protocol,
				hostname: url.hostname,
				...(url.port ? { port: url.port } : {}),
			}

			const exists = patterns.some((item) => (
				item.hostname === pattern.hostname && item.protocol === pattern.protocol
			))
			if (!exists) {
				patterns.push(pattern)
			}
		} catch {
			// ignore invalid url
		}
	})

	return patterns
}

const API_IMAGE_PATTERNS = buildApiImagePatterns()

// Сборка для Docker (демо-стенд на VPS): самодостаточный server.js без node_modules.
// На Vercel флаг не задан — там свой формат сборки.
const isStandaloneBuild = process.env.NEXT_OUTPUT === 'standalone'

const nextConfig: NextConfig = {
	...(isStandaloneBuild
		? {
			output: 'standalone',
			// Монорепо: трассировка зависимостей от корня, иначе workspace-пакеты не попадут в сборку.
			outputFileTracingRoot: path.resolve(process.cwd(), '../..'),
		}
		: {}),
	images: {
		formats: ['image/avif', 'image/webp'],
		minimumCacheTTL: 86400,
		loaderFile: './src/lib/images/loader.ts',
		qualities: [60, 75, 85],
		remotePatterns: [
			{
				protocol: 'http',
				hostname: '127.0.0.1',
				port: '8000',
			},
			{
				protocol: 'http',
				hostname: 'localhost',
				port: '8000',
			},
			{
				protocol: 'https',
				hostname: 'res.cloudinary.com',
			},
			{
				protocol: 'https',
				hostname: 'picsum.photos',
			},
			{
				protocol: 'https',
				hostname: 'i.postimg.cc',
			},
			{
				protocol: 'https',
				hostname: 'example.com',
			},
			...API_IMAGE_PATTERNS,
		],
	},
	async headers() {
		// Пока индексация закрыта (staging, демо-стенд), запрет дублируется заголовком:
		// robots.txt лишь просит не обходить сайт, а страница, на которую ведёт внешняя
		// ссылка (пост, портфолио), без X-Robots-Tag всё равно может попасть в выдачу.
		if (process.env.NEXT_PUBLIC_ALLOW_INDEXING === 'true') {
			return []
		}
		return [
			{
				source: '/:path*',
				headers: [{ key: 'X-Robots-Tag', value: 'noindex, nofollow' }],
			},
		]
	},
	async rewrites() {
		return [
			{
				source: '/:locale/catalog/categories/:slug',
				destination: '/:locale/catalog?category=:slug',
			},
		]
	},
}

export default withAnalyzer(withNextIntl(nextConfig))
