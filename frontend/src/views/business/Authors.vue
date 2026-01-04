<script setup>
import { AuthorService } from '@/client';
import { formatDateTime } from '@/utils';
import { FilterMatchMode } from '@primevue/core/api';
import { useToast } from 'primevue/usetoast';
import { onMounted, ref } from 'vue';
import { useRouter } from 'vue-router';

const toast = useToast();
const router = useRouter();
const dt = ref();
const authors = ref(null);
const authorDialog = ref(false);
const deleteAuthorDialog = ref(false);
const deleteAuthorsDialog = ref(false);
const author = ref({});
const selectedAuthors = ref();
const filters = ref({
    global: { value: null, matchMode: FilterMatchMode.CONTAINS }
});
const submitted = ref(false);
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

onMounted(() => {
    loadAuthors();
});

const loadAuthors = () => {
    loading.value = true;
    const params = {
        skip: lazyParams.value.first,
        limit: lazyParams.value.rows
    };
    AuthorService.readAuthors(params).then((data) => {
        authors.value = data.authors;
        totalRecords.value = data.count;
        loading.value = false;
    });
};

const navigateToPapers = (author) => {
    router.push({ path: '/papers', query: { authorId: author.id, authorName: author.name } });
};

const onPage = (event) => {
    lazyParams.value = { ...lazyParams.value, ...event };
    loadAuthors();
};

const openNew = () => {
    author.value = {};
    submitted.value = false;
    authorDialog.value = true;
};

const hideDialog = () => {
    authorDialog.value = false;
    submitted.value = false;
};

const saveAuthor = async () => {
    submitted.value = true;

    if (author.value.name && author.value.name.trim()) {
        try {
            const payload = { ...author.value };
            if (author.value.id) {
                await AuthorService.updateAuthor({ authorId: author.value.id, requestBody: payload });
                toast.add({ severity: 'success', summary: 'Successful', detail: 'Author Updated', life: 3000 });
            } else {
                await AuthorService.createAuthor({ requestBody: payload });
                toast.add({ severity: 'success', summary: 'Successful', detail: 'Author Created', life: 3000 });
            }
            authorDialog.value = false;
            author.value = {};
            loadAuthors();
        } catch (error) {
            toast.add({ severity: 'error', summary: 'Error', detail: error.message, life: 3000 });
        }
    }
};

const editAuthor = (editAuthor) => {
    author.value = { ...editAuthor };
    authorDialog.value = true;
};

const confirmDeleteAuthor = (deleteAuthor) => {
    author.value = deleteAuthor;
    deleteAuthorDialog.value = true;
};

const deleteAuthor = async () => {
    try {
        await AuthorService.deleteAuthor({ authorId: author.value.id });
        deleteAuthorDialog.value = false;
        author.value = {};
        toast.add({ severity: 'success', summary: 'Successful', detail: 'Author Deleted', life: 3000 });
        loadAuthors();
    } catch (error) {
        toast.add({ severity: 'error', summary: 'Error', detail: error.message, life: 3000 });
    }
};

const exportCSV = () => {
    dt.value.exportCSV();
};

const confirmDeleteSelected = () => {
    deleteAuthorsDialog.value = true;
};

const deleteSelectedAuthors = async () => {
    try {
        await Promise.all(selectedAuthors.value.map((val) => AuthorService.deleteAuthor({ authorId: val.id })));
        deleteAuthorsDialog.value = false;
        selectedAuthors.value = null;
        toast.add({ severity: 'success', summary: 'Successful', detail: 'Authors Deleted', life: 3000 });
        loadAuthors();
    } catch (error) {
        toast.add({ severity: 'error', summary: 'Error', detail: 'Failed to delete some authors', life: 3000 });
    }
};
</script>

<template>
    <div>
        <div class="card">
            <Toolbar class="mb-6">
                <template #start>
                    <Button label="New" icon="pi pi-plus" severity="secondary" class="mr-2" @click="openNew" />
                    <Button label="Delete" icon="pi pi-trash" severity="secondary" @click="confirmDeleteSelected" :disabled="!selectedAuthors || !selectedAuthors.length" />
                </template>

                <template #end>
                    <Button label="Export" icon="pi pi-upload" severity="secondary" @click="exportCSV($event)" />
                </template>
            </Toolbar>

            <DataTable
                ref="dt"
                v-model:selection="selectedAuthors"
                :value="authors"
                dataKey="id"
                :paginator="true"
                :rows="10"
                :filters="filters"
                paginatorTemplate="FirstPageLink PrevPageLink PageLinks NextPageLink LastPageLink CurrentPageReport RowsPerPageDropdown"
                :rowsPerPageOptions="[5, 10, 25]"
                currentPageReportTemplate="Showing {first} to {last} of {totalRecords} authors"
                :loading="loading"
                :lazy="true"
                :totalRecords="totalRecords"
                @page="onPage"
            >
                <template #empty> No authors found. </template>
                <template #header>
                    <div class="flex flex-wrap gap-2 items-center justify-between">
                        <h4 class="m-0">Manage Authors</h4>
                        <IconField>
                            <InputIcon>
                                <i class="pi pi-search" />
                            </InputIcon>
                            <InputText v-model="filters['global'].value" placeholder="Search..." />
                        </IconField>
                    </div>
                </template>

                <Column selectionMode="multiple" style="width: 3rem" :exportable="false"></Column>
                <Column field="name" header="Name" sortable style="min-width: 10rem">
                    <template #body="{ data }">
                        <span class="text-primary cursor-pointer hover:underline" @click="navigateToPapers(data)">{{ data.name }}</span>
                    </template>
                </Column>
                <Column field="email" header="Email" sortable style="min-width: 12rem"></Column>
                <Column field="phone" header="Phone" sortable style="min-width: 10rem"></Column>
                <Column field="created_at" header="Created At" sortable style="min-width: 12rem">
                    <template #body="{ data }">
                        {{ formatDateTime(new Date(data.created_at)) }}
                    </template>
                </Column>
                <Column field="updated_at" header="Updated At" sortable style="min-width: 12rem">
                    <template #body="{ data }">
                        {{ formatDateTime(new Date(data.updated_at)) }}
                    </template>
                </Column>
                <Column :exportable="false" style="min-width: 8rem">
                    <template #body="slotProps">
                        <Button icon="pi pi-pencil" outlined rounded class="mr-2" @click="editAuthor(slotProps.data)" />
                        <Button icon="pi pi-trash" outlined rounded severity="danger" @click="confirmDeleteAuthor(slotProps.data)" />
                    </template>
                </Column>
            </DataTable>
        </div>

        <Dialog v-model:visible="authorDialog" :style="{ width: '450px' }" header="Author Details" :modal="true">
            <div class="flex flex-col gap-6">
                <div>
                    <label for="name" class="block font-bold mb-3">Name</label>
                    <InputText id="name" v-model.trim="author.name" required="true" autofocus :invalid="submitted && !author.name" fluid />
                    <small v-if="submitted && !author.name" class="text-red-500">Name is required.</small>
                </div>
                <div>
                    <label for="email" class="block font-bold mb-3">Email</label>
                    <InputText id="email" v-model="author.email" fluid />
                </div>
                <div>
                    <label for="phone" class="block font-bold mb-3">Phone</label>
                    <InputText id="phone" v-model="author.phone" fluid />
                </div>
            </div>

            <template #footer>
                <Button label="Cancel" icon="pi pi-times" text @click="hideDialog" />
                <Button label="Save" icon="pi pi-check" @click="saveAuthor" />
            </template>
        </Dialog>

        <Dialog v-model:visible="deleteAuthorDialog" :style="{ width: '450px' }" header="Confirm" :modal="true">
            <div class="flex items-center gap-4">
                <i class="pi pi-exclamation-triangle !text-3xl" />
                <span v-if="author"
                    >Are you sure you want to delete <b>{{ author.name }}</b
                    >?</span
                >
            </div>
            <template #footer>
                <Button label="No" icon="pi pi-times" text @click="deleteAuthorDialog = false" />
                <Button label="Yes" icon="pi pi-check" @click="deleteAuthor" />
            </template>
        </Dialog>

        <Dialog v-model:visible="deleteAuthorsDialog" :style="{ width: '450px' }" header="Confirm" :modal="true">
            <div class="flex items-center gap-4">
                <i class="pi pi-exclamation-triangle !text-3xl" />
                <span v-if="author">Are you sure you want to delete the selected authors?</span>
            </div>
            <template #footer>
                <Button label="No" icon="pi pi-times" text @click="deleteAuthorsDialog = false" />
                <Button label="Yes" icon="pi pi-check" text @click="deleteSelectedAuthors" />
            </template>
        </Dialog>
    </div>
</template>
