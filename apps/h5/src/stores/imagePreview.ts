import { reactive } from 'vue'

/**
 * H5 全屏图片预览。
 *
 * 不用 window.open：移动端会离开当前页面，预览页没有关闭入口，
 * 返回手势还会直接退出 H5。这里改成页内浮层，并在打开时压入一条
 * 历史记录，让「返回 / 左滑」先关掉预览，而不是离开订单页。
 */
export const imagePreview = reactive({
  visible: false,
  url: '',
  pushed: false
})

let closing = false

function finish() {
  closing = false
  imagePreview.visible = false
  imagePreview.url = ''
  imagePreview.pushed = false
  document.body.style.overflow = ''
  window.removeEventListener('popstate', onPopState)
}

function onPopState() {
  if (!imagePreview.visible) return
  finish()
}

export function openImagePreview(url: string) {
  if (!url) return
  if (imagePreview.visible) {
    imagePreview.url = url
    return
  }
  imagePreview.url = url
  imagePreview.visible = true
  // 预览期间锁定背景滚动，避免手指滑动带动页面
  document.body.style.overflow = 'hidden'
  // 压入一条同 URL 的历史记录：返回手势只会消费它，不会退出当前页面
  window.history.pushState({ __h5ImagePreview: true }, '')
  imagePreview.pushed = true
  window.addEventListener('popstate', onPopState)
}

export function closeImagePreview() {
  if (!imagePreview.visible || closing) return
  if (imagePreview.pushed) {
    // 由 popstate 收尾，保证历史栈成对，不会多退一页
    closing = true
    window.history.back()
    return
  }
  finish()
}
