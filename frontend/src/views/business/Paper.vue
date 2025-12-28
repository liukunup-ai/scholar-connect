<script setup>
import { PapersService } from '@/client';
import { FilterMatchMode } from '@primevue/core/api';
import { useToast } from 'primevue/usetoast';
import { onMounted, ref } from 'vue';

const toast = useToast();
const dt = ref();
const papers = ref([]);
const loading = ref(true);
const totalRecords = ref(0);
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
        if (selectedAuthorId.value) {
            params.authorId = selectedAuthorId.value;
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

const exportCSV = () => {
    dt.value.exportCSV();
};

onMounted(() => {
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
                    <Button label="Export" icon="pi pi-upload" severity="secondary" @click="exportCSV($event)" />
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

                <Column field="arxiv_id" header="ID" sortable style="min-width: 8rem"></Column>
                <Column field="title" header="Title" sortable style="min-width: 14rem"></Column>
                <Column field="published" header="Published" sortable style="min-width: 10rem">
                    <template #body="slotProps">
                        {{ new Date(slotProps.data.published).toLocaleDateString() }}
                    </template>
                </Column>
                <Column field="authors" header="Authors" style="min-width: 14rem">
                    <template #body="slotProps">
                        <span v-if="slotProps.data.authors_list && slotProps.data.authors_list.length > 0">
                            <span v-for="(author, index) in slotProps.data.authors_list" :key="author.id">
                                <span 
                                    class="cursor-pointer text-blue-500 hover:underline font-medium"
                                    @click="filterByAuthor(author)"
                                    title="Filter by this author"
                                >
                                    {{ author.name }}
                                </span>
                                {{ index < slotProps.data.authors_list.length - 1 ? ', ' : '' }}
                            </span>
                        </span>
                        <span v-else>
                            <span v-for="(author, index) in slotProps.data.authors" :key="index">
                                {{ author.name }}{{ index < slotProps.data.authors.length - 1 ? ', ' : '' }}
                            </span>
                        </span>
                    </template>
                </Column>
                <Column field="summary" header="Summary" style="min-width: 20rem">
                     <template #body="slotProps">
                        <div class="truncate max-w-xs" :title="slotProps.data.summary">
                            {{ slotProps.data.summary }}
                        </div>
                    </template>
                </Column>
                <Column field="primary_category" header="Category" sortable style="min-width: 8rem"></Column>
                <Column header="Links" style="min-width: 8rem">
                    <template #body="slotProps">
                        <a :href="slotProps.data.pdf_url" target="_blank" class="text-blue-500 mr-2 hover:underline" v-if="slotProps.data.pdf_url">PDF</a>
                        <a :href="slotProps.data.html_url" target="_blank" class="text-blue-500 hover:underline">HTML</a>
                    </template>
                </Column>
            </DataTable>
        </div>
    </div>
</template>
