<script setup>
import { ref, onMounted, onUnmounted } from 'vue';
import { PapersService } from '@/client';
import CollectionDialog from '@/components/CollectionDialog.vue';

const searchQuery = ref('');
const searchType = ref('keyword');
const filters = ref([]);
const hasSearched = ref(false);
const results = ref([]);
const totalRecords = ref(0);
const loading = ref(false);
const first = ref(0);
const rows = ref(10);
const collectionDialogVisible = ref(false);
const selectedPaperId = ref(null);

const searchTypes = [
    { label: '关键词', value: 'keyword' },
    { label: '标题', value: 'title' },
    { label: '作者', value: 'author' },
    { label: '摘要', value: 'abstract' }
];

async function search(append = false) {
    if (loading.value && append) return;
    loading.value = true;
    try {
        const params = {
            skip: first.value,
            limit: rows.value,
            keyword: [],
            title: [],
            abstract: [],
            authorName: []
        };
        
        filters.value.forEach(f => {
            if (f.type === 'keyword') params.keyword.push(f.value);
            if (f.type === 'title') params.title.push(f.value);
            if (f.type === 'abstract') params.abstract.push(f.value);
            if (f.type === 'author') params.authorName.push(f.value);
        });
        
        if (params.keyword.length === 0) delete params.keyword;
        if (params.title.length === 0) delete params.title;
        if (params.abstract.length === 0) delete params.abstract;
        if (params.authorName.length === 0) delete params.authorName;

        const response = await PapersService.readPapers(params);
        
        if (append) {
            results.value = [...results.value, ...response.papers];
        } else {
            results.value = response.papers;
        }
        totalRecords.value = response.count;
    } catch (e) {
        console.error(e);
        if (!append) {
            results.value = [];
            totalRecords.value = 0;
        }
    } finally {
        loading.value = false;
    }
}

function handleScroll() {
    const bottomOfWindow = document.documentElement.scrollTop + window.innerHeight >= document.documentElement.offsetHeight - 500;
    if (bottomOfWindow && !loading.value && results.value.length < totalRecords.value) {
        first.value += rows.value;
        search(true);
    }
}

function handleSearch() {
    if (!searchQuery.value.trim()) return;
    
    const typeLabel = searchTypes.find(t => t.value === searchType.value).label;
    filters.value.push({
        type: searchType.value,
        value: searchQuery.value,
        label: `${typeLabel}: ${searchQuery.value}`
    });
    searchQuery.value = '';
    hasSearched.value = true;
    first.value = 0;
    search();
}

function removeFilter(index) {
    filters.value.splice(index, 1);
    if (filters.value.length === 0) {
        hasSearched.value = false;
        results.value = [];
        totalRecords.value = 0;
    } else {
        first.value = 0;
        search();
    }
}

function formatDate(dateString) {
    if (!dateString) return '';
    return new Date(dateString).toLocaleDateString();
}

function highlightText(text) {
    if (!text) return '';
    
    const keywords = filters.value
        .filter(f => f.type === 'keyword')
        .map(f => f.value)
        .filter(k => k && k.trim().length > 0);
        
    if (keywords.length === 0) return text;
    
    // Escape special regex characters in keywords
    const escapedKeywords = keywords.map(k => k.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'));
    const pattern = new RegExp(`(${escapedKeywords.join('|')})`, 'gi');
    
    return text.replace(pattern, '<span class="bg-yellow-200">$1</span>');
}

function showCollectionDialog(paperId) {
    selectedPaperId.value = paperId;
    collectionDialogVisible.value = true;
}

function onCollected() {
    // Optional: refresh the paper list or update UI
    console.log('Paper collected successfully');
}

onMounted(() => {
    window.addEventListener('scroll', handleScroll);
});

onUnmounted(() => {
    window.removeEventListener('scroll', handleScroll);
});
</script>

<template>
    <div class="card min-h-screen">
        <div class="flex flex-col items-center w-full max-w-7xl mx-auto pt-10">
            <!-- 标题 -->
            <h1 class="text-4xl font-bold mb-8 text-primary">Scholar Search</h1>
            
            <!-- 搜索框区域 -->
            <div class="w-full flex gap-2 mb-4">
                <Select v-model="searchType" :options="searchTypes" optionLabel="label" optionValue="value" class="w-32" />
                <InputGroup class="flex-1">
                    <InputText v-model="searchQuery" placeholder="输入关键词并回车添加过滤条件..." @keyup.enter="handleSearch" />
                    <Button icon="pi pi-search" @click="handleSearch" :loading="loading" />
                </InputGroup>
            </div>

            <!-- 过滤条件展示 -->
            <div v-if="filters.length > 0" class="w-full flex flex-wrap gap-2 mb-6">
                <div v-for="(filter, index) in filters" :key="index" 
                     class="bg-primary/10 text-primary px-3 py-1 rounded-full flex items-center gap-2 border border-primary/20">
                    <span class="font-medium">{{ filter.label }}</span>
                    <i class="pi pi-times cursor-pointer hover:text-red-500" @click="removeFilter(index)"></i>
                </div>
                <Button label="清除所有" link size="small" class="text-red-500" @click="filters = []; hasSearched = false; results = []; totalRecords = 0" />
            </div>

            <!-- 结果展示 -->
            <div v-if="hasSearched" class="w-full">
                <DataView :value="results" layout="grid">
                    <template #grid="slotProps">
                        <div class="columns-1 md:columns-2 gap-4">
                            <div v-for="(item, index) in slotProps.items" :key="index" class="break-inside-avoid mb-4">
                                <div class="p-4 border rounded-lg hover:shadow-md transition-shadow bg-white flex flex-col">
                                    <div class="flex justify-between items-start gap-2 mb-1">
                                        <h3 class="text-xl font-bold text-blue-600 cursor-pointer hover:underline flex-1" v-html="highlightText(item.title)"></h3>
                                        <div class="flex items-center gap-2 shrink-0">
                                            <Tag :value="item.primary_category" severity="info"></Tag>
                                            <Button 
                                                icon="pi pi-star" 
                                                text 
                                                rounded
                                                severity="secondary"
                                                @click="showCollectionDialog(item.id)"
                                                v-tooltip.top="'收藏'"
                                            />
                                        </div>
                                    </div>
                                    <div class="text-sm text-gray-600 mb-2 flex gap-2 items-center flex-wrap">
                                        <div class="flex flex-wrap gap-1">
                                            <template v-if="item.authors && item.authors.length > 0">
                                                <template v-for="(author, idx) in item.authors" :key="author.id || idx">
                                                    <router-link :to="'/author/' + author.id" target="_blank" class="font-semibold hover:text-blue-600 hover:underline" v-html="highlightText(author.name)"></router-link>
                                                    <span v-if="idx < item.authors.length - 1">, </span>
                                                </template>
                                            </template>
                                            <span v-else class="font-semibold">Unknown Author</span>
                                        </div>
                                        <span>•</span>
                                        <span>{{ formatDate(item.published) }}</span>
                                    </div>
                                    <p class="text-gray-800 leading-relaxed" v-html="highlightText(item.summary)"></p>
                                </div>
                            </div>
                        </div>
                    </template>
                    <template #empty>
                        <div class="text-center py-10 text-gray-500 bg-gray-50 rounded-lg">
                            <i class="pi pi-search text-4xl mb-2"></i>
                            <p>没有找到匹配的结果，请尝试减少过滤条件</p>
                        </div>
                    </template>
                </DataView>
                
                <div v-if="loading" class="flex justify-center py-4">
                    <i class="pi pi-spin pi-spinner text-2xl text-primary"></i>
                </div>
            </div>
            
            <!-- 初始状态提示 -->
            <div v-else class="text-center text-gray-400 mt-10">
                <p>输入关键词开始搜索学术资源</p>
                <p class="text-sm mt-2">支持按标题、作者、摘要等多维度逐步过滤</p>
            </div>
        </div>
        <ScrollTop />
        
        <!-- Collection Dialog -->
        <CollectionDialog 
            v-model:visible="collectionDialogVisible"
            :paper-id="selectedPaperId"
            @collected="onCollected"
        />
    </div>
</template>
