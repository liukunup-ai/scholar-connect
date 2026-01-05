<script setup>
import { ref, onMounted, computed } from 'vue';
import { CollectionsService, PapersService } from '@/client';
import { useToast } from 'primevue/usetoast';
import { useConfirm } from 'primevue/useconfirm';

const toast = useToast();
const confirm = useConfirm();

const collections = ref([]);
const papers = ref([]);
const tags = ref([]);
const loading = ref(false);
const selectedTagId = ref(null);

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

async function loadTags() {
    try {
        const response = await CollectionsService.readCollectionTags({ limit: 1000 });
        tags.value = response.tags;
    } catch (e) {
        console.error('Failed to load tags:', e);
    }
}

async function loadCollections() {
    loading.value = true;
    try {
        const params = selectedTagId.value 
            ? { tagId: selectedTagId.value, limit: 1000 }
            : { limit: 1000 };
        
        const response = await CollectionsService.readPaperCollections(params);
        collections.value = response.collections;
        
        // Load paper details for each collection
        if (collections.value.length > 0) {
            await loadPaperDetails();
        } else {
            papers.value = [];
        }
    } catch (e) {
        console.error('Failed to load collections:', e);
        toast.add({
            severity: 'error',
            summary: '错误',
            detail: '加载收藏失败',
            life: 3000
        });
    } finally {
        loading.value = false;
    }
}

async function loadPaperDetails() {
    try {
        // Get unique paper IDs
        const paperIds = [...new Set(collections.value.map(c => c.paper_id))];
        
        // Load all papers (in a real app, you might want to batch this)
        const paperPromises = paperIds.map(id => 
            PapersService.readPapers({ skip: 0, limit: 1 }).catch(() => null)
        );
        
        // For now, we'll create a mapping of collection to paper
        papers.value = collections.value.map(collection => {
            const tag = tags.value.find(t => t.id === collection.tag_id);
            return {
                collection,
                tag,
                // Paper details would be loaded here in a real implementation
                // For now, we'll just use the collection data
            };
        });
    } catch (e) {
        console.error('Failed to load paper details:', e);
    }
}

function confirmRemove(collectionId) {
    confirm.require({
        message: '确定要从收藏中移除这篇论文吗？',
        header: '确认移除',
        icon: 'pi pi-exclamation-triangle',
        acceptLabel: '移除',
        rejectLabel: '取消',
        accept: () => removeFromCollection(collectionId)
    });
}

async function removeFromCollection(collectionId) {
    loading.value = true;
    try {
        await CollectionsService.deletePaperCollection({ collectionId });
        toast.add({
            severity: 'success',
            summary: '成功',
            detail: '已从收藏中移除',
            life: 3000
        });
        await loadCollections();
    } catch (e) {
        console.error('Failed to remove from collection:', e);
        toast.add({
            severity: 'error',
            summary: '错误',
            detail: '移除失败',
            life: 3000
        });
    } finally {
        loading.value = false;
    }
}

function onTagChange() {
    loadCollections();
}

onMounted(async () => {
    await loadTags();
    await loadCollections();
});
</script>

<template>
    <div class="card">
        <div class="flex flex-col gap-4 mb-6">
            <h2 class="text-2xl font-bold">我的收藏</h2>
            
            <div class="flex gap-2 items-center">
                <label class="font-semibold">筛选标签:</label>
                <TreeSelect 
                    v-model="selectedTagId" 
                    :options="tagsTree" 
                    placeholder="全部标签"
                    class="w-64"
                    showClear
                    @change="onTagChange"
                />
                <router-link to="/collection-tags">
                    <Button 
                        label="管理标签" 
                        icon="pi pi-cog" 
                        text
                    />
                </router-link>
            </div>
        </div>

        <div v-if="loading" class="flex justify-center py-10">
            <i class="pi pi-spin pi-spinner text-2xl text-primary"></i>
        </div>

        <div v-else-if="collections.length === 0" class="text-center py-10 text-gray-500">
            <i class="pi pi-star text-4xl mb-2"></i>
            <p>还没有收藏任何论文</p>
            <p class="text-sm mt-2">在搜索页面点击论文卡片上的收藏按钮添加收藏</p>
        </div>

        <div v-else class="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            <div 
                v-for="item in papers" 
                :key="item.collection.id"
                class="p-4 border rounded-lg hover:shadow-md transition-shadow bg-white"
            >
                <div class="flex justify-between items-start gap-2 mb-2">
                    <div class="flex items-center gap-2">
                        <i 
                            class="pi pi-tag" 
                            :style="{ color: item.tag?.color || '#3B82F6' }"
                        ></i>
                        <Tag :value="item.tag?.name || '未分类'" severity="info" />
                    </div>
                    <Button 
                        icon="pi pi-trash" 
                        text 
                        rounded 
                        size="small"
                        severity="danger"
                        @click="confirmRemove(item.collection.id)"
                    />
                </div>
                
                <div class="text-sm text-gray-500 mb-2">
                    收藏于: {{ new Date(item.collection.created_at).toLocaleDateString() }}
                </div>

                <div v-if="item.collection.note" class="text-sm text-gray-700 italic border-l-2 border-gray-300 pl-2 mb-2">
                    {{ item.collection.note }}
                </div>

                <div class="text-xs text-gray-400">
                    Paper ID: {{ item.collection.paper_id }}
                </div>
            </div>
        </div>
    </div>
</template>
