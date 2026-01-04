<script setup>
import { PapersService } from '@/client';
import { FilterMatchMode } from '@primevue/core/api';
import { useToast } from 'primevue/usetoast';
import { onMounted, ref } from 'vue';
import { useRoute } from 'vue-router';

const toast = useToast();
const route = useRoute();
const dt = ref();
const papers = ref([]);
const loading = ref(true);
const totalRecords = ref(0);
const layout = ref('grid');
const advancedSearchVisible = ref(false);
const searchParams = ref({
    title: '',
    authorName: '',
    abstract: '',
    dateRange: null
});

const lazyParams = ref({
    first: 0,
    rows: 10,
    page: 0,
    sortField: null,
    sortOrder: null,
    filters: {
        global: { value: null, matchMode: FilterMatchMode.CONTAINS }
    }
});
const filters = ref({
    global: { value: null, matchMode: FilterMatchMode.CONTAINS }
});
const selectedAuthorId = ref(null);
const selectedAuthorName = ref(null);

const loadPapers = async () => {
    loading.value = true;
    try {
        const params = {
            skip: lazyParams.value.first,
            limit: lazyParams.value.rows
        };
        
        if (searchParams.value.title) params.title = searchParams.value.title;
        if (searchParams.value.authorName) params.authorName = searchParams.value.authorName;
        if (searchParams.value.abstract) params.abstract = searchParams.value.abstract;
        if (searchParams.value.dateRange && searchParams.value.dateRange.length === 2) {
            if (searchParams.value.dateRange[0]) params.startDate = searchParams.value.dateRange[0].toISOString();
            if (searchParams.value.dateRange[1]) params.endDate = searchParams.value.dateRange[1].toISOString();
        }

        if (selectedAuthorId.value) {
            params.authorId = selectedAuthorId.value;
        }
        
        // Global filter fallback
        if (filters.value.global.value) {
             params.keyword = filters.value.global.value;
        }

        const response = await PapersService.readPapers(params);
        papers.value = response.papers;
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

const onSort = (event) => {
    lazyParams.value = { ...lazyParams.value, ...event };
    loadPapers();
};

const onFilter = (event) => {
    lazyParams.value = { ...lazyParams.value, ...event };
    loadPapers();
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

const openAdvancedSearch = () => {
    advancedSearchVisible.value = true;
};

const performAdvancedSearch = () => {
    lazyParams.value.first = 0;
    loadPapers();
    advancedSearchVisible.value = false;
};

const clearAdvancedSearch = () => {
    searchParams.value = {
        title: '',
        authorName: '',
        abstract: '',
        dateRange: null
    };
    loadPapers();
};

const exportCSV = () => {
    // dt.value.exportCSV(); // DataView doesn't have exportCSV built-in like DataTable
    toast.add({ severity: 'info', summary: 'Info', detail: 'Export not implemented for DataView', life: 3000 });
};

onMounted(() => {
    if (route.query.authorId) {
        selectedAuthorId.value = route.query.authorId;
    }
    if (route.query.authorName) {
        selectedAuthorName.value = route.query.authorName;
    }
    loadPapers();
});
</script>

<template>
    <div>
        <div class="card">
            <Toolbar class="mb-6">
                <template #start>
                    <div class="font-semibold text-xl">ArXiv Papers</div>
                    <Chip v-if="selectedAuthorId" :label="`Author: ${selectedAuthorName}`" removable @remove="clearAuthorFilter" class="ml-4" />
                </template>

                <template #end>
                    <Button label="Advanced Search" icon="pi pi-search-plus" class="mr-2" @click="openAdvancedSearch" />
                    <Button label="Export" icon="pi pi-upload" severity="secondary" @click="exportCSV" />
                </template>
            </Toolbar>

            <DataTable
                ref="dt"
                :value="papers"
                :lazy="true"
                :paginator="true"
                :rows="10"
                :totalRecords="totalRecords"
                :loading="loading"
                @page="onPage"
                @sort="onSort"
                @filter="onFilter"
                :filters="filters"
                paginatorTemplate="FirstPageLink PrevPageLink PageLinks NextPageLink LastPageLink CurrentPageReport RowsPerPageDropdown"
                :rowsPerPageOptions="[5, 10, 25]"
                currentPageReportTemplate="Showing {first} to {last} of {totalRecords} papers"
            >
                <template #header>
                    <div class="flex flex-wrap gap-2 items-center justify-between">
                        <h4 class="m-0">Manage Papers</h4>
                        <IconField>
                            <InputIcon>
                                <i class="pi pi-search" />
                            </InputIcon>
                            <InputText v-model="filters['global'].value" placeholder="Search..." />
                        </IconField>
                    </div>
                </template>
                <template #empty>No papers found.</template>

                <Column field="arxiv_id" header="ID" sortable style="min-width: 8rem"></Column>
                <Column field="title" header="Title" sortable style="min-width: 14rem"></Column>
                <Column field="authors" header="Authors" style="min-width: 14rem">
                    <template #body="slotProps">
                        <span v-if="slotProps.data.authors && slotProps.data.authors.length > 0">
                            <span v-for="(author, index) in slotProps.data.authors" :key="author.id">
                                <span 
                                    class="cursor-pointer text-blue-500 hover:underline font-medium"
                                    @click="filterByAuthor(author)"
                                    title="Filter by this author"
                                >
                                    {{ author.name }}
                                </span>
                                {{ index < slotProps.data.authors.length - 1 ? ', ' : '' }}
                            </span>
                        </span>
                    </template>
                </Column>
                <Column field="summary" header="Summary" style="min-width: 48rem">
                     <template #body="slotProps">
                        <div :title="slotProps.data.summary">
                            {{ slotProps.data.summary }}
                        </div>
                    </template>
                </Column>
                <Column field="primary_category" header="Category" sortable style="min-width: 8rem"></Column>
                <Column field="published" header="Published" sortable style="min-width: 10rem">
                    <template #body="slotProps">
                        {{ new Date(slotProps.data.published).toLocaleDateString() }}
                    </template>
                </Column>
                <Column header="Links" style="min-width: 8rem">
                    <template #body="slotProps">
                        <a :href="slotProps.data.pdf_url" target="_blank" class="text-blue-500 mr-2 hover:underline" v-if="slotProps.data.pdf_url">PDF</a>
                        <a :href="slotProps.data.html_url" target="_blank" class="text-blue-500 mr-2 hover:underline" v-if="slotProps.data.html_url">HTML</a>
                        <a :href="slotProps.data.doi_url" target="_blank" class="text-blue-500 hover:underline" v-if="slotProps.data.doi_url">DOI</a>
                    </template>
                </Column>
            </DataTable>
        </div>
    </div>
</template>
