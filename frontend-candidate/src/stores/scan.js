import { defineStore } from 'pinia'

/** 扫码结果整页展示所需的临时数据，不落本地存储 */
export const useScanStore = defineStore('scan', {
  state: () => ({
    result: null,
    scannedAt: 0
  }),
  actions: {
    setResult(result) {
      this.result = result
      this.scannedAt = Date.now()
    },
    clear() {
      this.result = null
      this.scannedAt = 0
    }
  }
})
