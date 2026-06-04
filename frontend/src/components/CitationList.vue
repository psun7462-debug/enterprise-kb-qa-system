<template>
  <a-collapse v-if="citations.length" size="small" ghost class="citation-collapse">
    <a-collapse-panel key="citations" :header="`引用 ${citations.length}`">
      <a-list :data-source="citations" size="small">
        <template #renderItem="{ item, index }">
          <a-list-item>
            <div class="citation">
              <div class="citation-head">
                <a-tag color="blue">来源 {{ index + 1 }}</a-tag>
                <span>{{ item.document_name }}</span>
                <span class="muted">片段 {{ item.chunk_index }} · 相似度 {{ item.score.toFixed(3) }}</span>
              </div>
              <div class="citation-content">{{ item.content }}</div>
            </div>
          </a-list-item>
        </template>
      </a-list>
    </a-collapse-panel>
  </a-collapse>
</template>

<script setup lang="ts">
import type { Citation } from '@/types';

defineProps<{
  citations: Citation[];
}>();
</script>

<style scoped>
.citation-collapse {
  width: min(760px, 88%);
  margin-top: 8px;
}

.citation {
  width: 100%;
}

.citation-head {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 8px;
}

.citation-content {
  max-height: 120px;
  overflow: auto;
  color: #344054;
  line-height: 1.6;
  white-space: pre-wrap;
}
</style>
