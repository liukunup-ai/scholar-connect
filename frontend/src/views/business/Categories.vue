<script setup>
import { CategoryService } from '@/client';
import { formatDateTime } from '@/utils';
import { FilterMatchMode } from '@primevue/core/api';
import { useToast } from 'primevue/usetoast';
import { onMounted, ref } from 'vue';

const toast = useToast();
const dt = ref();
const categories = ref(null);
const categoryDialog = ref(false);
const deleteCategoryDialog = ref(false);
const deleteCategoriesDialog = ref(false);
const category = ref({});
const selectedCategories = ref();
const filters = ref({
    global: { value: null, matchMode: FilterMatchMode.CONTAINS }
});
const submitted = ref(false);
const loading = ref(true);

onMounted(() => {
    loadCategories();
});

const loadCategories = () => {
    loading.value = true;
    CategoryService.readCategories({ limit: 1000 }).then((data) => {
        categories.value = data.data;
        loading.value = false;
    });
};

const openNew = () => {
    category.value = {};
    submitted.value = false;
    categoryDialog.value = true;
};

const hideDialog = () => {
    categoryDialog.value = false;
    submitted.value = false;
};

const saveCategory = async () => {
    submitted.value = true;

    if (category.value.name?.trim() && category.value.code?.trim()) {
        try {
            const payload = { ...category.value };
            if (category.value.id) {
                await CategoryService.updateCategory({ categoryId: category.value.id, requestBody: payload });
                toast.add({ severity: 'success', summary: 'Successful', detail: 'Category Updated', life: 3000 });
            } else {
                await CategoryService.createCategory({ requestBody: payload });
                toast.add({ severity: 'success', summary: 'Successful', detail: 'Category Created', life: 3000 });
            }
            categoryDialog.value = false;
            category.value = {};
            loadCategories();
        } catch (error) {
            toast.add({ severity: 'error', summary: 'Error', detail: error.message, life: 3000 });
        }
    }
};

const editCategory = (editCategory) => {
    category.value = { ...editCategory };
    categoryDialog.value = true;
};

const confirmDeleteCategory = (deleteCategory) => {
    category.value = deleteCategory;
    deleteCategoryDialog.value = true;
};

const deleteCategory = async () => {
    try {
        await CategoryService.deleteCategory({ categoryId: category.value.id });
        deleteCategoryDialog.value = false;
        category.value = {};
        toast.add({ severity: 'success', summary: 'Successful', detail: 'Category Deleted', life: 3000 });
        loadCategories();
    } catch (error) {
        toast.add({ severity: 'error', summary: 'Error', detail: error.message, life: 3000 });
    }
};

const exportCSV = () => {
    dt.value.exportCSV();
};

const confirmDeleteSelected = () => {
    deleteCategoriesDialog.value = true;
};

const deleteSelectedCategories = async () => {
    try {
        await Promise.all(selectedCategories.value.map((val) => CategoryService.deleteCategory({ categoryId: val.id })));
        deleteCategoriesDialog.value = false;
        selectedCategories.value = null;
        toast.add({ severity: 'success', summary: 'Successful', detail: 'Categories Deleted', life: 3000 });
        loadCategories();
    } catch (error) {
        toast.add({ severity: 'error', summary: 'Error', detail: 'Failed to delete some categories', life: 3000 });
    }
};
</script>

<template>
    <div>
        <div class="card">
            <Toolbar class="mb-6">
                <template #start>
                    <Button label="New" icon="pi pi-plus" severity="secondary" class="mr-2" @click="openNew" />
                    <Button label="Delete" icon="pi pi-trash" severity="secondary" @click="confirmDeleteSelected" :disabled="!selectedCategories || !selectedCategories.length" />
                </template>

                <template #end>
                    <Button label="Export" icon="pi pi-upload" severity="secondary" @click="exportCSV($event)" />
                </template>
            </Toolbar>

            <DataTable
                ref="dt"
                v-model:selection="selectedCategories"
                :value="categories"
                dataKey="id"
                :paginator="true"
                :rows="10"
                :filters="filters"
                paginatorTemplate="FirstPageLink PrevPageLink PageLinks NextPageLink LastPageLink CurrentPageReport RowsPerPageDropdown"
                :rowsPerPageOptions="[5, 10, 25]"
                currentPageReportTemplate="Showing {first} to {last} of {totalRecords} categories"
                :loading="loading"
            >
                <template #empty> No categories found. </template>
                <template #header>
                    <div class="flex flex-wrap gap-2 items-center justify-between">
                        <h4 class="m-0">Manage Categories</h4>
                        <IconField>
                            <InputIcon>
                                <i class="pi pi-search" />
                            </InputIcon>
                            <InputText v-model="filters['global'].value" placeholder="Search..." />
                        </IconField>
                    </div>
                </template>

                <Column selectionMode="multiple" style="width: 3rem" :exportable="false"></Column>
                <Column field="code" header="Code" sortable style="min-width: 10rem"></Column>
                <Column field="name" header="Name" sortable style="min-width: 10rem">
                    <template #body="{ data }">
                        <span v-tooltip.top="{ value: data.name, class: 'wide-tooltip' }">{{ data.name_translated || data.name }}</span>
                    </template>
                </Column>
                <Column field="description" header="Description" sortable style="min-width: 16rem">
                    <template #body="{ data }">
                        <span v-tooltip.top="{ value: data.description, class: 'wide-tooltip' }">{{ data.description_translated || data.description }}</span>
                    </template>
                </Column>
                <Column :exportable="false" style="min-width: 8rem">
                    <template #body="slotProps">
                        <Button icon="pi pi-pencil" outlined rounded class="mr-2" @click="editCategory(slotProps.data)" />
                        <Button icon="pi pi-trash" outlined rounded severity="danger" @click="confirmDeleteCategory(slotProps.data)" />
                    </template>
                </Column>
            </DataTable>
        </div>

        <Dialog v-model:visible="categoryDialog" :style="{ width: '450px' }" header="Category Details" :modal="true">
            <div class="flex flex-col gap-6">
                <div>
                    <label for="code" class="block font-bold mb-3">Code</label>
                    <InputText id="code" v-model.trim="category.code" required="true" autofocus :invalid="submitted && !category.code" fluid />
                    <small v-if="submitted && !category.code" class="text-red-500">Code is required.</small>
                </div>
                <div>
                    <label for="name" class="block font-bold mb-3">Name</label>
                    <InputText id="name" v-model.trim="category.name" required="true" :invalid="submitted && !category.name" fluid />
                    <small v-if="submitted && !category.name" class="text-red-500">Name is required.</small>
                </div>
                <div>
                    <label for="name_translated" class="block font-bold mb-3">Name (Translated)</label>
                    <InputText id="name_translated" v-model.trim="category.name_translated" fluid />
                </div>
                <div>
                    <label for="description" class="block font-bold mb-3">Description</label>
                    <Textarea id="description" v-model="category.description" required="true" rows="3" cols="20" fluid />
                </div>
                <div>
                    <label for="description_translated" class="block font-bold mb-3">Description (Translated)</label>
                    <Textarea id="description_translated" v-model="category.description_translated" rows="3" cols="20" fluid />
                </div>
            </div>

            <template #footer>
                <Button label="Cancel" icon="pi pi-times" text @click="hideDialog" />
                <Button label="Save" icon="pi pi-check" @click="saveCategory" />
            </template>
        </Dialog>

        <Dialog v-model:visible="deleteCategoryDialog" :style="{ width: '450px' }" header="Confirm" :modal="true">
            <div class="flex items-center gap-4">
                <i class="pi pi-exclamation-triangle !text-3xl" />
                <span v-if="category"
                    >Are you sure you want to delete <b>{{ category.name }}</b
                    >?</span
                >
            </div>
            <template #footer>
                <Button label="No" icon="pi pi-times" text @click="deleteCategoryDialog = false" />
                <Button label="Yes" icon="pi pi-check" @click="deleteCategory" />
            </template>
        </Dialog>

        <Dialog v-model:visible="deleteCategoriesDialog" :style="{ width: '450px' }" header="Confirm" :modal="true">
            <div class="flex items-center gap-4">
                <i class="pi pi-exclamation-triangle !text-3xl" />
                <span v-if="category">Are you sure you want to delete the selected categories?</span>
            </div>
            <template #footer>
                <Button label="No" icon="pi pi-times" text @click="deleteCategoriesDialog = false" />
                <Button label="Yes" icon="pi pi-check" text @click="deleteSelectedCategories" />
            </template>
        </Dialog>
    </div>
</template>
