<script setup>
import { PapersService } from '@/client';
import { useToast } from 'primevue/usetoast';
import { onMounted, ref } from 'vue';

const toast = useToast();
const papers = ref([]);
const loading = ref(false);
const totalRecords = ref(0);
const lazyParams = ref({
    first: 0,
    rows: 10,
    page: 0,
    sortField: null,
    sortOrder: null
});

// Search filters
const keyword = ref('');
const dateRange = ref(null); // [start, end]
const selectedAuthorId = ref(null);
const selectedAuthorName = ref(null);

const loadPapers = async () => {
    loading.value = true;
    try {
        const params = {
            skip: lazyParams.value.first,
            limit: lazyParams.value.rows,
            keyword: keyword.value || null,
            authorId: selectedAuthorId.value || null
        };
        
        if (dateRange.value && dateRange.value[0]) {
            params.startDate = dateRange.value[0].toISOString();
        }
        if (dateRange.value && dateRange.value[1]) {
            const endDate = new Date(dateRange.value[1]);
            endDate.setHours(23, 59, 59, 999);
            params.endDate = endDate.toISOString();
        }

        const response = await PapersService.readPapers(params);
        papers.value = response.data;
        totalRecords.value = response.count;
    } catch (error) {
        console.error(error);
        toast.add({ severity: 'error', summary: 'Error', detail: 'Failed to load papers', life: 3000 });
    } finally {
        loading.value = false;
    }
};

const onPage = (event) => {
    lazyParams.value = { ...lazyParams.value, ...event };
    loadPapers();
};

const onSearch = () => {
    lazyParams.value.first = 0;
    lazyParams.value.page = 0;
    loadPapers();
};

const onClear = () => {
    keyword.value = '';
    dateRange.value = null;
    selectedAuthorId.value = null;
    selectedAuthorName.value = null;
    onSearch();
};

const filterByAuthor = (author) => {
    selectedAuthorId.value = author.id;
    selectedAuthorName.value = author.name;
    loadPapers();
};

const clearAuthorFilter = () => {
    selectedAuthorId.value = null;
    selectedAuthorName.value = null;
    loadPapers();
};

onMounted(() => {
    loadPapers();
});
</script>

<template>
    <div class="card">
        <div class="font-semibold text-xl mb-4">Paper Search</div>
        
        <div class="flex flex-col md:flex-row gap-4 mb-6">
            <div class="flex-1">
                <label for="keyword" class="block font-medium mb-2">Keyword</label>
                <InputText id="keyword" v-model="keyword" placeholder="Search title or summary..." class="w-full" @keydown.enter="onSearch" />
            </div>
            <div class="flex-1">
                <label for="dateRange" class="block font-medium mb-2">Date Range</label>
                <DatePicker id="dateRange" v-model="dateRange" selectionMode="range" :manualInput="false" showIcon fluid />
            </div>
            <div class="flex items-end gap-2">
                <Button label="Search" icon="pi pi-search" @click="onSearch" />
                <Button label="Clear" icon="pi pi-times" severity="secondary" @click="onClear" />
            </div>
        </div>

        <div v-if="selectedAuthorId" class="mb-4">
            <Chip :label="`Author: ${selectedAuthorName}`" removable @remove="clearAuthorFilter" />
        </div>

        <DataTable
            :value="papers"
            :lazy="true"
            :paginator="true"
            :rows="lazyParams.rows"
            :totalRecords="totalRecords"
            :loading="loading"
            @page="onPage"
            tableStyle="min-width: 50rem"
        >
            <Column field="title" header="Title">
                <template #body="slotProps">
                    <a :href="slotProps.data.link" target="_blank" class="font-medium text-primary hover:underline">{{ slotProps.data.title }}</a>
                </template>
            </Column>
            <Column field="published" header="Published">
                <template #body="slotProps">
                    {{ new Date(slotProps.data.published).toLocaleDateString() }}
                </template>
            </Column>
            <Column field="authors_list" header="Authors">
                <template #body="slotProps">
                    <div class="flex flex-wrap gap-1">
                        <span 
                            v-for="author in slotProps.data.authors_list" 
                            :key="author.id" 
                            class="cursor-pointer text-primary hover:underline"
                            @click="filterByAuthor(author)"
                        >
                            {{ author.name }}
                        </span>
                    </div>
                </template>
            </Column>
            <Column field="summary" header="Summary">
                <template #body="slotProps">
                    <div class="line-clamp-3" :title="slotProps.data.summary">{{ slotProps.data.summary }}</div>
                </template>
            </Column>
        </DataTable>
    </div>
</template>
