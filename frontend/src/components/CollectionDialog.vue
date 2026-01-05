<script setup>
import { ref, onMounted, computed } from 'vue';
import { CollectionsService } from '@/client';
import { useToast } from 'primevue/usetoast';

const props = defineProps({
    visible: {
        type: Boolean,
        default: false
    },
    paperId: {
        type: String,
        required: true
    }
});

const emit = defineEmits(['update:visible', 'collected']);

const toast = useToast();
const tags = ref([]);
const selectedTagId = ref(null);
const note = ref('');
const loading = ref(false);
const submitting = ref(false);

const dialogVisible = computed({
    get: () => props.visible,
    set: (val) => emit('update:visible', val)
});

// Transform flat tags to tree structure for TreeSelect
const tagsTree = computed(() => {
    const buildTree = (parentId = null) => {
        return tags.value
            .filter(tag => tag.parent_id === parentId)
            .map(tag => ({
                key: tag.id,
                label: tag.name,
                data: tag,
                children: buildTree(tag.id)
            }));
    };
    return buildTree();
});

async function loadTags() {
    loading.value = true;
    try {
        const response = await CollectionsService.readCollectionTags({ limit: 1000 });
        tags.value = response.tags;
    } catch (e) {
        console.error('Failed to load tags:', e);
        toast.add({
            severity: 'error',
            summary: '错误',
            detail: '加载标签失败',
            life: 3000
        });
    } finally {
        loading.value = false;
    }
}

async function handleCollect() {
    if (!selectedTagId.value) {
        toast.add({
            severity: 'warn',
            summary: '提示',
            detail: '请选择收藏标签',
            life: 3000
        });
        return;
    }

    submitting.value = true;
    try {
        await CollectionsService.createPaperCollection({
            requestBody: {
                paper_id: props.paperId,
                tag_id: selectedTagId.value,
                note: note.value || null
            }
        });

        toast.add({
            severity: 'success',
            summary: '成功',
            detail: '收藏成功',
            life: 3000
        });

        emit('collected');
        dialogVisible.value = false;
        selectedTagId.value = null;
        note.value = '';
    } catch (e) {
        console.error('Failed to collect paper:', e);
        const errorMsg = e.body?.detail || '收藏失败';
        toast.add({
            severity: 'error',
            summary: '错误',
            detail: errorMsg,
            life: 3000
        });
    } finally {
        submitting.value = false;
    }
}

onMounted(() => {
    if (props.visible) {
        loadTags();
    }
});

// Load tags when dialog opens
function onShow() {
    loadTags();
}
</script>

<template>
    <Dialog 
        v-model:visible="dialogVisible" 
        modal 
        header="收藏论文" 
        :style="{ width: '30rem' }"
        @show="onShow"
    >
        <div class="flex flex-col gap-4">
            <div class="flex flex-col gap-2">
                <label for="tag">收藏标签</label>
                <TreeSelect 
                    v-model="selectedTagId" 
                    :options="tagsTree" 
                    placeholder="选择标签"
                    :loading="loading"
                    class="w-full"
                />
            </div>

            <div class="flex flex-col gap-2">
                <label for="note">备注（可选）</label>
                <Textarea 
                    v-model="note" 
                    rows="3" 
                    placeholder="添加备注..."
                    class="w-full"
                />
            </div>
        </div>

        <template #footer>
            <Button 
                label="取消" 
                text 
                @click="dialogVisible = false" 
                :disabled="submitting"
            />
            <Button 
                label="收藏" 
                @click="handleCollect" 
                :loading="submitting"
            />
        </template>
    </Dialog>
</template>
