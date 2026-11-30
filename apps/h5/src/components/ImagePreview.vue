<template>
  <div v-if="imagePreview.visible" class="image-preview" @click="closeImagePreview">
    <button type="button" class="image-preview-close" aria-label="关闭图片预览" @click.stop="closeImagePreview">×</button>
    <img :src="imagePreview.url" alt="图片预览" />
  </div>
</template>

<script setup lang="ts">
import { imagePreview, closeImagePreview } from '../stores/imagePreview'
</script>

<style scoped>
.image-preview {
  position: fixed;
  inset: 0;
  z-index: 999;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  background: rgba(12, 18, 15, .94);
  overscroll-behavior: contain;
}
.image-preview img {
  max-width: 100%;
  max-height: 100%;
  object-fit: contain;
  border-radius: 8px;
}
.image-preview-close {
  position: absolute;
  top: calc(env(safe-area-inset-top, 0px) + 14px);
  right: 16px;
  width: 40px;
  height: 40px;
  display: grid;
  place-items: center;
  border: none;
  border-radius: 50%;
  background: rgba(255, 255, 255, .16);
  color: #fff;
  font-size: 26px;
  line-height: 1;
}
</style>
