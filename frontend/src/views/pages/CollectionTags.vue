<script setup>
import { ref, onMounted, computed } from 'vue';
import { CollectionsService } from '@/client';
import { useToast } from 'primevue/usetoast';
import { useConfirm } from 'primevue/useconfirm';

const toast = useToast();
const confirm = useConfirm();

const tags = ref([]);
const loading = ref(false);
const tagDialogVisible = ref(false);
const editingTag = ref(null);
const tagForm = ref({
    name: '',
    parent_id: null,
    color: '#3B82F6',
    description: ''
});

// Transform flat tags to tree structure
const tagsTree = computed(() => {
    const buildTree = (parentId = null) => {
        return tags.value
            .filter(tag => tag.parent_id === parentId)
            .map(tag => ({
                key: tag.id,
                label: tag.name,
                data: tag,
                style: tag.color ? `color: ${tag.color}` : '',
                children: buildTree(tag.id)
            }));
    };
    return buildTree();
});

// Options for parent tag selection (exclude current tag and its descendants)
const parentTagOptions = computed(() => {
    if (!editingTag.value) {
        return buildParentOptions();
    }
    
    // Exclude current tag and its descendants
    const excludeIds = new Set([editingTag.value.id]);
    const addDescendants = (tagId) => {
        tags.value
            .filter(t => t.parent_id === tagId)
            .forEach(t => {
                excludeIds.add(t.id);
                addDescendants(t.id);
            });
    };
    addDescendants(editingTag.value.id);
    
    return buildParentOptions(null, excludeIds);
});

function buildParentOptions(parentId = null, excludeIds = new Set()) {
    return tags.value
        .filter(tag => tag.parent_id === parentId && !excludeIds.has(tag.id))
        .map(tag => ({
            key: tag.id,
            label: tag.name,
            data: tag,
            children: buildParentOptions(tag.id, excludeIds)
        }));
}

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

function openCreateDialog() {
    editingTag.value = null;
    tagForm.value = {
        name: '',
        parent_id: null,
        color: '#3B82F6',
        description: ''
    };
    tagDialogVisible.value = true;
}

function openEditDialog(tag) {
    editingTag.value = tag;
    tagForm.value = {
        name: tag.name,
        parent_id: tag.parent_id,
        color: tag.color || '#3B82F6',
        description: tag.description || ''
    };
    tagDialogVisible.value = true;
}

async function saveTag() {
    if (!tagForm.value.name.trim()) {
        toast.add({
            severity: 'warn',
            summary: '提示',
            detail: '请输入标签名称',
            life: 3000
        });
        return;
    }

    loading.value = true;
    try {
        if (editingTag.value) {
            await CollectionsService.updateCollectionTag({
                tagId: editingTag.value.id,
                requestBody: tagForm.value
            });
            toast.add({
                severity: 'success',
                summary: '成功',
                detail: '标签更新成功',
                life: 3000
            });
        } else {
            await CollectionsService.createCollectionTag({
                requestBody: tagForm.value
            });
            toast.add({
                severity: 'success',
                summary: '成功',
                detail: '标签创建成功',
                life: 3000
            });
        }
        tagDialogVisible.value = false;
        await loadTags();
    } catch (e) {
        console.error('Failed to save tag:', e);
        const errorMsg = e.body?.detail || '保存失败';
        toast.add({
            severity: 'error',
            summary: '错误',
            detail: errorMsg,
            life: 3000
        });
    } finally {
        loading.value = false;
    }
}

function confirmDelete(tag) {
    confirm.require({
        message: `确定要删除标签 "${tag.name}" 吗？`,
        header: '确认删除',
        icon: 'pi pi-exclamation-triangle',
        acceptLabel: '删除',
        rejectLabel: '取消',
        accept: () => deleteTag(tag.id)
    });
}

async function deleteTag(tagId) {
    loading.value = true;
    try {
        await CollectionsService.deleteCollectionTag({ tagId });
        toast.add({
            severity: 'success',
            summary: '成功',
            detail: '标签删除成功',
            life: 3000
        });
        await loadTags();
    } catch (e) {
        console.error('Failed to delete tag:', e);
        const errorMsg = e.body?.detail || '删除失败';
        toast.add({
            severity: 'error',
            summary: '错误',
            detail: errorMsg,
            life: 3000
        });
    } finally {
        loading.value = false;
    }
}

onMounted(() => {
    loadTags();
});
</script>

<template>
    <div class="card">
        <div class="flex justify-between items-center mb-4">
            <h2 class="text-2xl font-bold">收藏标签管理</h2>
            <Button label="新建标签" icon="pi pi-plus" @click="openCreateDialog" />
        </div>

        <div v-if="loading && tags.length === 0" class="flex justify-center py-10">
            <i class="pi pi-spin pi-spinner text-2xl text-primary"></i>
        </div>

        <Tree 
            v-else-if="tagsTree.length > 0"
            :value="tagsTree" 
            class="w-full"
        >
            <template #default="{ node }">
                <div class="flex justify-between items-center w-full">
                    <div class="flex items-center gap-2">
                        <i 
                            class="pi pi-tag" 
                            :style="{ color: node.data.color || '#3B82F6' }"
                        ></i>
                        <span class="font-semibold">{{ node.label }}</span>
                        <span v-if="node.data.description" class="text-sm text-gray-500">
                            - {{ node.data.description }}
                        </span>
                    </div>
                    <div class="flex gap-1">
                        <Button 
                            icon="pi pi-pencil" 
                            text 
                            rounded 
                            size="small"
                            @click="openEditDialog(node.data)"
                        />
                        <Button 
                            icon="pi pi-trash" 
                            text 
                            rounded 
                            size="small"
                            severity="danger"
                            @click="confirmDelete(node.data)"
                        />
                    </div>
                </div>
            </template>
        </Tree>

        <div v-else class="text-center py-10 text-gray-500">
            <i class="pi pi-tag text-4xl mb-2"></i>
            <p>还没有标签，点击上方按钮创建第一个标签</p>
        </div>

        <!-- Tag Dialog -->
        <Dialog 
            v-model:visible="tagDialogVisible" 
            modal 
            :header="editingTag ? '编辑标签' : '新建标签'" 
            :style="{ width: '30rem' }"
        >
            <div class="flex flex-col gap-4">
                <div class="flex flex-col gap-2">
                    <label for="name">标签名称 *</label>
                    <InputText 
                        v-model="tagForm.name" 
                        placeholder="输入标签名称"
                    />
                </div>

                <div class="flex flex-col gap-2">
                    <label for="parent">父标签（可选）</label>
                    <TreeSelect 
                        v-model="tagForm.parent_id" 
                        :options="parentTagOptions" 
                        placeholder="选择父标签"
                    />
                </div>

                <div class="flex flex-col gap-2">
                    <label for="color">颜色</label>
                    <ColorPicker v-model="tagForm.color" format="hex" />
                </div>

                <div class="flex flex-col gap-2">
                    <label for="description">描述（可选）</label>
                    <Textarea 
                        v-model="tagForm.description" 
                        rows="3" 
                        placeholder="添加描述..."
                    />
                </div>
            </div>

            <template #footer>
                <Button 
                    label="取消" 
                    text 
                    @click="tagDialogVisible = false" 
                    :disabled="loading"
                />
                <Button 
                    :label="editingTag ? '更新' : '创建'" 
                    @click="saveTag" 
                    :loading="loading"
                />
            </template>
        </Dialog>
    </div>
</template>
