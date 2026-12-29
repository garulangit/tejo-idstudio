<script setup lang="ts">
import { ref, watch } from "vue";
import { useStudio } from "./store";
const emit = defineEmits<{ loaded: [id: string] }>();
const a = useStudio(),
  src = ref(""),
  props = defineProps<{ id: string }>();
watch(
  () => props.id,
  async (id) => {
    src.value = "";
    try {
      const url = await a.request("thumb", { id });
      if (props.id === id) src.value = url;
    } catch (e) {
      a.error = String(e);
    }
  },
  { immediate: true },
);
</script>
<template>
  <img
    v-if="src"
    loading="lazy"
    @load="emit('loaded', props.id)"
    :src="src"
    alt="Kandidat foto"
  />
</template>
