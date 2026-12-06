export const MOTION = {
  duration: {
    micro: 0.16,
    ui: 0.2,
    page: 0.22
  },
  ease: {
    outQuint: [
      0.22,
      1,
      0.36,
      1
    ] as const
  }
} as const

export type MotionTokens = typeof MOTION
