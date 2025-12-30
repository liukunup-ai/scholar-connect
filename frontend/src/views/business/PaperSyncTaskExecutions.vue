<script setup>
import { PaperSyncTaskExecutionService } from '@/client';
import { FilterMatchMode } from '@primevue/core/api';
import { useToast } from 'primevue/usetoast';
import { onMounted, ref } from 'vue';

const toast = useToast();
const dt = ref();
const executions = ref(null);
const deleteExecutionDialog = ref(false);
const execution = ref({});
const selectedExecutions = ref();
const filters = ref({
    global: { value: null, matchMode: FilterMatchMode.CONTAINS }
});
const loading = ref(true);

const executionStatuses = [
    { label: 'Pending', value: 'pending', severity: 'info' },
    { label: 'Running', value: 'running', severity: 'warn' },
    { label: 'Success', value: 'success', severity: 'success' },
    { label: 'Failed', value: 'failed', severity: 'danger' }
];

onMounted(() => {
    loadExecutions();
});

const loadExecutions = async () => {
    loading.value = true;
    try {
        const data = await PaperSyncTaskExecutionService.readPaperSyncTaskExecutions();
        executions.value = data.data;
    } catch (error) {
        console.error(error);
        toast.add({ severity: 'error', summary: 'Error', detail: 'Failed to load executions', life: 3000 });
    } finally {
        loading.value = false;
    }
};

const confirmDeleteExecution = (exec) => {
    execution.value = exec;
    deleteExecutionDialog.value = true;
};

const deleteExecution = async () => {
    try {
        await PaperSyncTaskExecutionService.deletePaperSyncTaskExecution(execution.value.id);
        executions.value = executions.value.filter((val) => val.id !== execution.value.id);
        deleteExecutionDialog.value = false;
        execution.value = {};
        toast.add({ severity: 'success', summary: 'Successful', detail: 'Execution Deleted', life: 3000 });
    } catch (error) {
        console.error(error);
        toast.add({ severity: 'error', summary: 'Error', detail: 'Failed to delete execution', life: 3000 });
    }
};

const getStatusLabel = (status) => {
    const s = executionStatuses.find(s => s.value === status);
    return s ? s.label : status;
};

const getStatusSeverity = (status) => {
    const s = executionStatuses.find(s => s.value === status);
    return s ? s.severity : 'info';
};

const formatDate = (value) => {
    if (!value) return '-';
    return new Date(value).toLocaleString();
};
</script>

<template>
    <div>
        <div class="card">
            <Toolbar class="mb-6">
                <template #start>
                    <h4 class="m-0">Paper Sync Task Executions</h4>
                </template>

                <template #end>
                    <Button label="Refresh" icon="pi pi-refresh" severity="secondary" @click="loadExecutions" />
                </template>
            </Toolbar>

            <DataTable
                ref="dt"
                :value="executions"
                v-model:selection="selectedExecutions"
                dataKey="id"
                :paginator="true"
                :rows="10"
                :filters="filters"
                paginatorTemplate="FirstPageLink PrevPageLink PageLinks NextPageLink LastPageLink CurrentPageReport RowsPerPageDropdown"
                :rowsPerPageOptions="[5, 10, 25]"
                currentPageReportTemplate="Showing {first} to {last} of {totalRecords} executions"
                :loading="loading"
            >
                <template #header>
                    <div class="flex flex-wrap gap-2 items-center justify-between">
                        <span class="p-input-icon-left">
                            <i class="pi pi-search" />
                            <InputText v-model="filters['global'].value" placeholder="Search..." />
                        </span>
                    </div>
                </template>
                <template #empty>No paper sync task executions found.</template>

                <Column field="task_name" header="Task Name" sortable style="min-width: 12rem"></Column>
                <Column field="status" header="Status" sortable style="min-width: 8rem">
                    <template #body="slotProps">
                        <Tag :severity="getStatusSeverity(slotProps.data.status)" :value="getStatusLabel(slotProps.data.status)" />
                    </template>
                </Column>
                <Column field="started_at" header="Started At" sortable style="min-width: 10rem">
                    <template #body="slotProps">
                        {{ formatDate(slotProps.data.started_at) }}
                    </template>
                </Column>
                <Column field="completed_at" header="Completed At" sortable style="min-width: 10rem">
                    <template #body="slotProps">
                        {{ formatDate(slotProps.data.completed_at) }}
                    </template>
                </Column>
                <Column field="total_items" header="Items" sortable style="min-width: 6rem"></Column>
                <Column field="total_pages" header="Pages" sortable style="min-width: 6rem"></Column>
                <Column :exportable="false" style="min-width: 8rem">
                    <template #body="slotProps">
                        <Button icon="pi pi-trash" outlined rounded severity="danger" @click="confirmDeleteExecution(slotProps.data)" />
                    </template>
                </Column>
            </DataTable>
        </div>

        <Dialog v-model:visible="deleteExecutionDialog" :style="{ width: '450px' }" header="Confirm" :modal="true">
            <div class="flex items-center gap-4">
                <i class="pi pi-exclamation-triangle !text-3xl" />
                <span v-if="execution">Are you sure you want to delete this execution?</span>
            </div>
            <template #footer>
                <Button label="No" icon="pi pi-times" text @click="deleteExecutionDialog = false" />
                <Button label="Yes" icon="pi pi-check" @click="deleteExecution" />
            </template>
        </Dialog>
    </div>
</template>
