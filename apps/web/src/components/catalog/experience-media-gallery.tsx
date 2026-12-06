'use client'

import {
  useEffect,
  useMemo,
  useState,
  type CSSProperties,
} from 'react'
import Image from 'next/image'
import {
  ChevronLeft,
  ChevronRight,
  Maximize2,
} from 'lucide-react'
import type { Swiper as SwiperInstance } from 'swiper/types'
import {
  Swiper,
  SwiperSlide,
} from 'swiper/react'

import 'swiper/css'

import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'
import { cn } from '@/lib/utils'
import { isLocalImageUrl } from '@/lib/images/is-local-image-url'
import { CroppedImage } from '@/components/ui/cropped-image'

type GalleryItem = {
  src: string
  alt: string
  /** Вертикальное выравнивание кадрирования, 0…100. У каждого фото своё. */
  positionY?: number | null
}

type GalleryLabels = {
  open: string
  prev: string
  next: string
  counter: (current: number, total: number) => string
}

type Props = {
  items: GalleryItem[]
  title: string
  labels: GalleryLabels
  className?: string
  heightClassName?: string
  // Плейсхолдер (у услуги нет изображений): без полноэкранного просмотра и счётчика.
  isPlaceholder?: boolean
}

export function ExperienceMediaGallery({
  items,
  title,
  labels,
  className,
  heightClassName = 'aspect-[4/3] sm:aspect-[16/10] lg:aspect-[16/9]',
  isPlaceholder = false,
}: Props) {
  const normalizedItems = useMemo(() => (
    items
      .map((item) => ({
        ...item,
        src: item.src?.trim(),
      }))
      .filter((item) => item.src)
  ), [items])

  const [
    activeIndex,
    setActiveIndex,
  ] = useState(0)
  const [
    isOpen,
    setIsOpen,
  ] = useState(false)
  const [
    mainSwiper,
    setMainSwiper,
  ] = useState<SwiperInstance | null>(null)
  const [
    modalSwiper,
    setModalSwiper,
  ] = useState<SwiperInstance | null>(null)

  useEffect(() => {
    if (normalizedItems.length < 2) {
      return
    }

    const handleKeyDown = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement | null
      if (!target) {
        return
      }

      const tagName = target.tagName.toLowerCase()
      if (
        tagName === 'input' ||
        tagName === 'textarea' ||
        tagName === 'select' ||
        target.isContentEditable
      ) {
        return
      }

      if (event.key !== 'ArrowLeft' && event.key !== 'ArrowRight') {
        return
      }

      event.preventDefault()

      // В модалке листаем полноэкранный слайдер, иначе - основной.
      const swiper = isOpen ? modalSwiper : mainSwiper
      if (!swiper) {
        return
      }

      if (event.key === 'ArrowLeft') {
        swiper.slidePrev()
        return
      }

      swiper.slideNext()
    }

    window.addEventListener('keydown', handleKeyDown)

    return () => {
      window.removeEventListener('keydown', handleKeyDown)
    }
  }, [
    isOpen,
    mainSwiper,
    modalSwiper,
    normalizedItems.length
  ])

  const safeIndex = Math.min(
    activeIndex,
    Math.max(normalizedItems.length - 1, 0)
  )

  const syncMainSwiperToIndex = (index: number) => {
    const normalizedIndex = Math.max(
      0,
      Math.min(index, normalizedItems.length - 1)
    )
    setActiveIndex(normalizedIndex)
    if (mainSwiper) {
      mainSwiper.slideToLoop(normalizedIndex)
    }
  }

  const closeModalAndSync = () => {
    const indexToSync = modalSwiper?.realIndex ?? activeIndex
    syncMainSwiperToIndex(indexToSync)
    setIsOpen(false)
  }

  if (normalizedItems.length === 0) {
    return null
  }

  return (
    <>
      <div
        className={cn(
          'relative w-full min-w-0 overflow-hidden rounded-lg border border-border shadow-(--elevation-1)',
          className
        )}
      >
        <div className={cn('relative w-full', heightClassName)}>
          <Swiper
            slidesPerView={1}
            loop
            onSlideChange={(swiper) => setActiveIndex(swiper.realIndex)}
            onSwiper={setMainSwiper}
            className="h-full w-full"
          >
            {normalizedItems.map((item, index) => {
              const image = (
                <CroppedImage
                  src={item.src}
                  alt={item.alt ?? title}
                  title={item.alt ?? title}
                  positionY={item.positionY}
                  sizes="(max-width: 1024px) 100vw, 60vw"
                  priority={index === 0}
                />
              )
              return (
                <SwiperSlide
                  key={item.src}
                  className="h-full w-full"
                >
                  {isPlaceholder ? (
                    <div className="relative h-full w-full">{image}</div>
                  ) : (
                    <button
                      type="button"
                      aria-label={labels.open}
                      onClick={() => setIsOpen(true)}
                      className="relative h-full w-full cursor-zoom-in"
                    >
                      {image}
                    </button>
                  )}
                </SwiperSlide>
              )
            })}
          </Swiper>
        </div>

        {normalizedItems.length > 1 && (
          <>
            <button
              type="button"
              aria-label={labels.prev}
              onClick={() => mainSwiper?.slidePrev()}
              className="absolute left-3 top-1/2 z-10 flex h-10 w-10 -translate-y-1/2 items-center justify-center rounded-full border border-white/20 bg-black/35 text-white backdrop-blur transition-all duration-200 ease-out hover:bg-black/45 cursor-pointer"
            >
              <ChevronLeft className="h-5 w-5" />
            </button>
            <button
              type="button"
              aria-label={labels.next}
              onClick={() => mainSwiper?.slideNext()}
              className="absolute right-3 top-1/2 z-10 flex h-10 w-10 -translate-y-1/2 items-center justify-center rounded-full border border-white/20 bg-black/35 text-white backdrop-blur transition-all duration-200 ease-out hover:bg-black/45 cursor-pointer"
            >
              <ChevronRight className="h-5 w-5" />
            </button>
          </>
        )}

        {!isPlaceholder && (
          <div className="absolute bottom-3 left-1/2 z-10 flex -translate-x-1/2 items-center gap-2 rounded-full border border-white/15 bg-black/40 px-3 py-1 text-xs font-medium text-white backdrop-blur">
            {labels.counter(safeIndex + 1, normalizedItems.length)}
          </div>
        )}

        {!isPlaceholder && (
          <div className="pointer-events-none absolute right-3 top-3 z-10 flex h-7 w-7 items-center justify-center rounded-sm border border-white/20 bg-black/35 text-white backdrop-blur">
            <Maximize2 className="h-4 w-4" />
            <span className="sr-only">{labels.open}</span>
          </div>
        )}
      </div>

      <Dialog
        open={isOpen}
        onOpenChange={(open) => {
          if (open) {
            setIsOpen(true)
            return
          }

          closeModalAndSync()
        }}
      >
        <DialogContent
          className="max-w-none overflow-hidden border border-white/10 bg-black/90 p-0 text-white"
          style={{
            width: '99vw',
            // Появление — только затуханием, без масштаба. Диалог занимает почти
            // весь экран и держит внутри размытый фон: масштабирование заставляло
            // браузер пересчитывать это размытие на каждом кадре, и открытие
            // заметно подтормаживало на больших мониторах. Переменные ставим
            // инлайном, а не классом `zoom-in-100`: у одинаковых по специфичности
            // утилит исход решал бы порядок правил в собранном CSS.
            '--tw-enter-scale': 1,
            '--tw-exit-scale': 1,
          } as CSSProperties}
        >
          <DialogHeader className="sr-only">
            <DialogTitle>{title}</DialogTitle>
            <DialogDescription>
              {labels.counter(safeIndex + 1, normalizedItems.length)}
            </DialogDescription>
          </DialogHeader>

          {/* Blurred background */}
          <div className="pointer-events-none absolute inset-0">
            <Image
              src={normalizedItems[activeIndex]?.src ?? ''}
              alt=""
              fill
              className="object-cover opacity-30"
              style={{ filter: 'blur(60px)' }}
              // Картинку под таким размытием не рассмотреть, поэтому просим у CDN
              // крошечный вариант: полноразмерный кадр здесь стоил лишней загрузки
              // и декодирования ровно в момент открытия, когда занят каждый кадр.
              sizes="64px"
              quality={20}
              unoptimized={isLocalImageUrl(normalizedItems[activeIndex]?.src ?? '')}
            />
          </div>

          <div
            className="relative z-10 flex h-full flex-col pt-2 sm:pt-3 md:pt-4 min-w-0 cursor-zoom-out"
            onClick={closeModalAndSync}
          >
            <div className="flex items-center justify-between pr-10 text-sm text-white/80 pl-3 sm:pl-4 md:pl-5">
              <span>{labels.counter(safeIndex + 1, normalizedItems.length)}</span>
              <span className="text-xs text-white/60">{title}</span>
            </div>
            <hr className="mt-2 border-white/10"/>

            <div className="relative flex w-full min-w-0 items-center justify-center rounded-lg px-2 sm:px-3 md:px-4 py-0.5">
              <Swiper
                slidesPerView={1}
                initialSlide={safeIndex}
                loop
                autoHeight
                onSlideChange={(swiper) => setActiveIndex(swiper.realIndex)}
                onSwiper={setModalSwiper}
                className="w-full"
              >
                {normalizedItems.map((item, index) => (
                  <SwiperSlide
                    key={`modal-${item.src}`}
                    className="w-full"
                  >
                    <div className="flex w-full items-center justify-center">
                      <Image
                        src={item.src}
                        alt={item.alt ?? title}
                        title={item.alt ?? title}
                        width={1600}
                        height={1000}
                        className="h-auto max-h-[80vh] w-full object-contain"
                        sizes="100vw"
                        // Приоритет — только открытому кадру. Раньше его получали все
                        // слайды разом: галерея из девяти фото начинала открытие с
                        // девяти полноразмерных загрузок и девяти декодирований.
                        priority={index === safeIndex}
                        loading={index === safeIndex ? undefined : 'lazy'}
                        unoptimized={isLocalImageUrl(item.src)}
                      />
                    </div>
                  </SwiperSlide>
                ))}
              </Swiper>

              {normalizedItems.length > 1 && (
                <>
                  <button
                    type="button"
                    aria-label={labels.prev}
                    onClick={(e) => {
                      e.stopPropagation()
                      modalSwiper?.slidePrev()
                    }}
                    className="absolute left-4 top-1/2 z-10 flex h-12 w-12 -translate-y-1/2 items-center justify-center rounded-full border border-white/20 bg-black/50 text-white backdrop-blur transition-all duration-200 ease-out hover:bg-black/65 cursor-pointer"
                  >
                    <ChevronLeft className="h-6 w-6" />
                  </button>
                  <button
                    type="button"
                    aria-label={labels.next}
                    onClick={(e) => {
                      e.stopPropagation()
                      modalSwiper?.slideNext()
                    }}
                    className="absolute right-4 top-1/2 z-10 flex h-12 w-12 -translate-y-1/2 items-center justify-center rounded-full border border-white/20 bg-black/50 text-white backdrop-blur transition-all duration-200 ease-out hover:bg-black/65 cursor-pointer"
                  >
                    <ChevronRight className="h-6 w-6" />
                  </button>
                </>
              )}
            </div>
          </div>
        </DialogContent>
      </Dialog>
    </>
  )
}
