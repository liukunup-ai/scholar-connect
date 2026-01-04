<script setup>
import { LlmProviderService } from '@/client';
import { formatDateTime } from '@/utils';
import { FilterMatchMode } from '@primevue/core/api';
import { useToast } from 'primevue/usetoast';
import { onMounted, ref } from 'vue';

const toast = useToast();
const dt = ref();
const providers = ref(null);
const providerDialog = ref(false);
const deleteProviderDialog = ref(false);
const deleteProvidersDialog = ref(false);
const provider = ref({});
const selectedProviders = ref();
const filters = ref({
    global: { value: null, matchMode: FilterMatchMode.CONTAINS }
});
const submitted = ref(false);
const loading = ref(true);

const providerTypes = ref([
    { label: 'Ollama', value: 'ollama' },
    { label: 'OpenAI', value: 'openai' }
]);

onMounted(() => {
    loadProviders();
});

const loadProviders = () => {
    loading.value = true;
    LlmProviderService.readLlmProviders().then((data) => {
        providers.value = data.data;
        loading.value = false;
    });
};

const openNew = () => {
    provider.value = {
        is_active: true,
        is_default: false,
        provider_type: 'ollama'
    };
    submitted.value = false;
    providerDialog.value = true;
};

const hideDialog = () => {
    providerDialog.value = false;
    submitted.value = false;
};

const saveProvider = async () => {
    submitted.value = true;

    if (provider.value.name && provider.value.name.trim() && provider.value.provider_type) {
        try {
            const payload = { ...provider.value };
            if (provider.value.id) {
                await LlmProviderService.updateLlmProvider({ providerId: provider.value.id, requestBody: payload });
                toast.add({ severity: 'success', summary: 'Successful', detail: 'Provider Updated', life: 3000 });
            } else {
                await LlmProviderService.createLlmProvider({ requestBody: payload });
                toast.add({ severity: 'success', summary: 'Successful', detail: 'Provider Created', life: 3000 });
            }
            providerDialog.value = false;
            provider.value = {};
            loadProviders();
        } catch (error) {
            toast.add({ severity: 'error', summary: 'Error', detail: error.message, life: 3000 });
        }
    }
};

const editProvider = (editProvider) => {
    provider.value = { ...editProvider };
    providerDialog.value = true;
};

const confirmDeleteProvider = (deleteProvider) => {
    provider.value = deleteProvider;
    deleteProviderDialog.value = true;
};

const deleteProvider = async () => {
    try {
        await LlmProviderService.deleteLlmProvider({ providerId: provider.value.id });
        deleteProviderDialog.value = false;
        provider.value = {};
        toast.add({ severity: 'success', summary: 'Successful', detail: 'Provider Deleted', life: 3000 });
        loadProviders();
    } catch (error) {
        toast.add({ severity: 'error', summary: 'Error', detail: error.message, life: 3000 });
    }
};

const exportCSV = () => {
    dt.value.exportCSV();
};

const confirmDeleteSelected = () => {
    deleteProvidersDialog.value = true;
};

const deleteSelectedProviders = async () => {
    try {
        await Promise.all(selectedProviders.value.map((val) => LlmProviderService.deleteLlmProvider({ providerId: val.id })));
        deleteProvidersDialog.value = false;
        selectedProviders.value = null;
        toast.add({ severity: 'success', summary: 'Successful', detail: 'Providers Deleted', life: 3000 });
        loadProviders();
    } catch (error) {
        toast.add({ severity: 'error', summary: 'Error', detail: 'Failed to delete some providers', life: 3000 });
    }
};
</script>

<template>
    <div>
        <div class="card">
            <Toolbar class="mb-6">
                <template #start>
                    <Button label="New" icon="pi pi-plus" severity="secondary" class="mr-2" @click="openNew" />
                    <Button label="Delete" icon="pi pi-trash" severity="secondary" @click="confirmDeleteSelected" :disabled="!selectedProviders || !selectedProviders.length" />
                </template>

                <template #end>
                    <Button label="Export" icon="pi pi-upload" severity="secondary" @click="exportCSV($event)" />
                </template>
            </Toolbar>

            <DataTable
                ref="dt"
                v-model:selection="selectedProviders"
                :value="providers"
                dataKey="id"
                :paginator="true"
                :rows="10"
                :filters="filters"
                paginatorTemplate="FirstPageLink PrevPageLink PageLinks NextPageLink LastPageLink CurrentPageReport RowsPerPageDropdown"
                :rowsPerPageOptions="[5, 10, 25]"
                currentPageReportTemplate="Showing {first} to {last} of {totalRecords} providers"
                :loading="loading"
            >
                <template #empty> No providers found. </template>
                <template #header>
                    <div class="flex flex-wrap gap-2 items-center justify-between">
                        <h4 class="m-0">Manage LLM Providers</h4>
                        <IconField>
                            <InputIcon>
                                <i class="pi pi-search" />
                            </InputIcon>
                            <InputText v-model="filters['global'].value" placeholder="Search..." />
                        </IconField>
                    </div>
                </template>

                <Column selectionMode="multiple" style="width: 3rem" :exportable="false"></Column>
                <Column field="name" header="Name" sortable style="min-width: 10rem"></Column>
                <Column field="provider_type" header="Type" sortable style="min-width: 8rem">
                    <template #body="{ data }">
                        <Tag :value="data.provider_type" :severity="data.provider_type === 'openai' ? 'success' : 'info'" />
                    </template>
                </Column>
                <Column field="base_url" header="Base URL" sortable style="min-width: 12rem"></Column>
                <Column field="model_name" header="Model Name" sortable style="min-width: 10rem"></Column>
                <Column field="is_active" header="Active" sortable style="min-width: 6rem">
                    <template #body="{ data }">
                        <i class="pi" :class="{ 'pi-check-circle text-green-500': data.is_active, 'pi-times-circle text-red-500': !data.is_active }"></i>
                    </template>
                </Column>
                <Column field="is_default" header="Default" sortable style="min-width: 6rem">
                    <template #body="{ data }">
                        <i class="pi" :class="{ 'pi-check-circle text-green-500': data.is_default, 'pi-times-circle text-gray-400': !data.is_default }"></i>
                    </template>
                </Column>
                <Column field="created_at" header="Created At" sortable style="min-width: 12rem">
                    <template #body="{ data }">
                        {{ formatDateTime(new Date(data.created_at)) }}
                    </template>
                </Column>
                <Column :exportable="false" style="min-width: 8rem">
                    <template #body="slotProps">
                        <Button icon="pi pi-pencil" outlined rounded class="mr-2" @click="editProvider(slotProps.data)" />
                        <Button icon="pi pi-trash" outlined rounded severity="danger" @click="confirmDeleteProvider(slotProps.data)" />
                    </template>
                </Column>
            </DataTable>
        </div>

        <Dialog v-model:visible="providerDialog" :style="{ width: '450px' }" header="Provider Details" :modal="true">
            <div class="flex flex-col gap-6">
                <div>
                    <label for="provider_type" class="block font-bold mb-3">Provider Type</label>
                    <Select id="provider_type" v-model="provider.provider_type" :options="providerTypes" optionLabel="label" optionValue="value" placeholder="Select a Provider Type" fluid />
                </div>
                <div>
                    <label for="name" class="block font-bold mb-3">Name</label>
                    <InputText id="name" v-model.trim="provider.name" required="true" autofocus :invalid="submitted && !provider.name" fluid />
                    <small v-if="submitted && !provider.name" class="text-red-500">Name is required.</small>
                </div>
                <div>
                    <label for="base_url" class="block font-bold mb-3">Base URL</label>
                    <InputText id="base_url" v-model.trim="provider.base_url" fluid />
                </div>
                <div>
                    <label for="api_key" class="block font-bold mb-3">API Key</label>
                    <Password id="api_key" v-model.trim="provider.api_key" :feedback="false" toggleMask fluid />
                </div>
                <div>
                    <label for="model_name" class="block font-bold mb-3">Model Name</label>
                    <InputText id="model_name" v-model.trim="provider.model_name" fluid />
                </div>
                <div class="flex items-center gap-4">
                    <div class="flex items-center">
                        <Checkbox v-model="provider.is_active" :binary="true" inputId="is_active" />
                        <label for="is_active" class="ml-2"> Active </label>
                    </div>
                    <div class="flex items-center">
                        <Checkbox v-model="provider.is_default" :binary="true" inputId="is_default" />
                        <label for="is_default" class="ml-2"> Default </label>
                    </div>
                </div>
            </div>

            <template #footer>
                <Button label="Cancel" icon="pi pi-times" text @click="hideDialog" />
                <Button label="Save" icon="pi pi-check" @click="saveProvider" />
            </template>
        </Dialog>

        <Dialog v-model:visible="deleteProviderDialog" :style="{ width: '450px' }" header="Confirm" :modal="true">
            <div class="flex items-center gap-4">
                <i class="pi pi-exclamation-triangle !text-3xl" />
                <span v-if="provider"
                    >Are you sure you want to delete <b>{{ provider.name }}</b
                    >?</span
                >
            </div>
            <template #footer>
                <Button label="No" icon="pi pi-times" text @click="deleteProviderDialog = false" />
                <Button label="Yes" icon="pi pi-check" @click="deleteProvider" />
            </template>
        </Dialog>

        <Dialog v-model:visible="deleteProvidersDialog" :style="{ width: '450px' }" header="Confirm" :modal="true">
            <div class="flex items-center gap-4">
                <i class="pi pi-exclamation-triangle !text-3xl" />
                <span v-if="provider">Are you sure you want to delete the selected providers?</span>
            </div>
            <template #footer>
                <Button label="No" icon="pi pi-times" text @click="deleteProvidersDialog = false" />
                <Button label="Yes" icon="pi pi-check" text @click="deleteSelectedProviders" />
            </template>
        </Dialog>
    </div>
</template>
