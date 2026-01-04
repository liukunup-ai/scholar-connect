<script setup>
import { CategoryService, PaperTaskService, TaskService } from '@/client';
import { FilterMatchMode } from '@primevue/core/api';
import { useToast } from 'primevue/usetoast';
import { computed, onMounted, ref } from 'vue';

const toast = useToast();
const dt = ref();
const tasks = ref(null);
const categories = ref([]);
const taskDialog = ref(false);
const deleteTaskDialog = ref(false);
const task = ref({});
const selectedTasks = ref();
const filters = ref({
    global: { value: null, matchMode: FilterMatchMode.CONTAINS }
});
const submitted = ref(false);
const loading = ref(true);
const historyDialog = ref(false);
const executions = ref([]);
const loadingExecutions = ref(false);
const currentTask = ref(null);

const timeRangeDates = ref();

const taskStatuses = [
    { label: 'Pending', value: 'pending', severity: 'info' },
    { label: 'Running', value: 'running', severity: 'warn' },
    { label: 'Success', value: 'success', severity: 'success' },
    { label: 'Failed', value: 'failed', severity: 'danger' },
    { label: 'Disabled', value: 'disabled', severity: 'secondary' }
];

const getCategoryLabel = (code) => {
    if (!code) return '-';
    const category = categories.value.find((c) => c.code === code);
    return category ? `${category.code} - ${category.name_translated || category.name}` : code;
};

const getCategoryTooltip = (code) => {
    if (!code) return null;
    const category = categories.value.find((c) => c.code === code);
    if (!category) return null;
    const name = category.name_translated || category.name;
    return name;
};

onMounted(() => {
    loadTasks();
    loadCategories();
});

const loadCategories = async () => {
    try {
        const data = await CategoryService.readCategories({ limit: 1000 });
        categories.value = data.data;
    } catch (error) {
        console.error(error);
        toast.add({ severity: 'error', summary: 'Error', detail: 'Failed to load categories', life: 3000 });
    }
};

const loadTasks = async () => {
    loading.value = true;
    try {
        const data = await PaperTaskService.readPaperTasks();
        tasks.value = data.data;
    } catch (error) {
        console.error(error);
        toast.add({ severity: 'error', summary: 'Error', detail: 'Failed to load tasks', life: 3000 });
    } finally {
        loading.value = false;
    }
};

const openNew = () => {
    task.value = {
        enabled: true,
        status: 'pending'
    };
    timeRangeDates.value = null;
    submitted.value = false;
    taskDialog.value = true;
};

const hideDialog = () => {
    taskDialog.value = false;
    submitted.value = false;
};

const saveTask = async () => {
    submitted.value = true;

    // Construct time range
    if (timeRangeDates.value && timeRangeDates.value[0] && timeRangeDates.value[1]) {
        const formatDate = (date) => {
            const d = new Date(date);
            d.setHours(0, 0, 0, 0);
            d.setMinutes(d.getMinutes() - d.getTimezoneOffset());
            return d.toISOString();
        };
        task.value.begin_date = formatDate(timeRangeDates.value[0]);
        task.value.end_date = formatDate(timeRangeDates.value[1]);
    } else {
        task.value.begin_date = null;
        task.value.end_date = null;
    }

    if (task.value.name && task.value.name.trim()) {
        try {
            if (task.value.id) {
                await PaperTaskService.updatePaperTask({
                    id: task.value.id,
                    requestBody: task.value
                });
                toast.add({ severity: 'success', summary: 'Successful', detail: 'Task Updated', life: 3000 });
            } else {
                await PaperTaskService.createPaperTask({
                    requestBody: task.value
                });
                toast.add({ severity: 'success', summary: 'Successful', detail: 'Task Created', life: 3000 });
            }
            taskDialog.value = false;
            task.value = {};
            loadTasks();
        } catch (error) {
            console.error(error);
            toast.add({ severity: 'error', summary: 'Error', detail: 'Failed to save task', life: 3000 });
        }
    }
};

const editTask = (editTask) => {
    task.value = { ...editTask };
    
    // Parse time range
    if (task.value.begin_date && task.value.end_date) {
        const getLocalDate = (dateStr) => {
            const d = new Date(dateStr);
            return new Date(d.getUTCFullYear(), d.getUTCMonth(), d.getUTCDate());
        };
        timeRangeDates.value = [getLocalDate(task.value.begin_date), getLocalDate(task.value.end_date)];
    } else {
        timeRangeDates.value = null;
    }

    taskDialog.value = true;
};

const setQuickDate = (type) => {
    const end = new Date();
    const start = new Date();
    if (type === 'month') {
        start.setMonth(start.getMonth() - 1);
    } else if (type === 'quarter') {
        start.setMonth(start.getMonth() - 3);
    } else if (type === 'year') {
        start.setFullYear(start.getFullYear() - 1);
    }
    timeRangeDates.value = [start, end];
};

const confirmDeleteTask = (editTask) => {
    task.value = editTask;
    deleteTaskDialog.value = true;
};

const deleteTask = async () => {
    try {
        await PaperTaskService.deletePaperTask({ id: task.value.id });
        deleteTaskDialog.value = false;
        task.value = {};
        toast.add({ severity: 'success', summary: 'Successful', detail: 'Task Deleted', life: 3000 });
        loadTasks();
    } catch (error) {
        console.error(error);
        toast.add({ severity: 'error', summary: 'Error', detail: 'Failed to delete task', life: 3000 });
    }
};

const getStatusLabel = (status) => {
    const s = taskStatuses.find(s => s.value === status);
    return s ? s.label : status;
};

const getStatusSeverity = (status) => {
    const s = taskStatuses.find(s => s.value === status);
    return s ? s.severity : 'info';
};

const viewExecutions = async (task) => {
    currentTask.value = task;
    historyDialog.value = true;
    if (task.task_id) {
        await loadExecutions(task.task_id);
    } else {
        executions.value = [];
    }
};

const loadExecutions = async (taskId) => {
    loadingExecutions.value = true;
    try {
        const data = await TaskService.getTaskExecutions({ taskId: taskId });
        executions.value = data.executions;
    } catch (error) {
        console.error(error);
        toast.add({ severity: 'error', summary: 'Error', detail: 'Failed to load executions', life: 3000 });
    } finally {
        loadingExecutions.value = false;
    }
};

const executeTask = async (paperTask) => {
    if (!paperTask.task_id) {
        toast.add({ severity: 'warn', summary: 'Warning', detail: 'No associated task found', life: 3000 });
        return;
    }
    try {
        await TaskService.triggerTask({ taskId: paperTask.task_id });
        toast.add({ severity: 'success', summary: 'Successful', detail: 'Task execution triggered', life: 3000 });
        loadTasks();
    } catch (error) {
        console.error(error);
        toast.add({ severity: 'error', summary: 'Error', detail: 'Failed to trigger task', life: 3000 });
    }
};

const toggleTaskStatus = async (paperTask) => {
    try {
        await PaperTaskService.updatePaperTask({
            id: paperTask.id,
            requestBody: {
                enabled: !paperTask.enabled
            }
        });
        toast.add({ severity: 'success', summary: 'Successful', detail: `Task ${!paperTask.enabled ? 'Enabled' : 'Disabled'}`, life: 3000 });
        loadTasks();
    } catch (error) {
        console.error(error);
        toast.add({ severity: 'error', summary: 'Error', detail: 'Failed to update task status', life: 3000 });
    }
};

const formatDateDisplay = (dateStr) => {
    if (!dateStr) return '';
    const date = new Date(dateStr);
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    return `${year}/${month}/${day}`;
};
</script>

<template>
    <div>
        <div class="card">
            <Toolbar class="mb-6">
                <template #start>
                    <Button label="New" icon="pi pi-plus" severity="secondary" class="mr-2" @click="openNew" />
                </template>

                <template #end>
                    <Button label="Export" icon="pi pi-upload" severity="secondary" @click="exportCSV($event)" />
                </template>
            </Toolbar>

            <DataTable
                ref="dt"
                :value="tasks"
                v-model:selection="selectedTasks"
                dataKey="id"
                :paginator="true"
                :rows="10"
                :filters="filters"
                paginatorTemplate="FirstPageLink PrevPageLink PageLinks NextPageLink LastPageLink CurrentPageReport RowsPerPageDropdown"
                :rowsPerPageOptions="[5, 10, 25]"
                currentPageReportTemplate="Showing {first} to {last} of {totalRecords} tasks"
                :loading="loading"
            >
                <template #header>
                    <div class="flex flex-wrap gap-2 items-center justify-between">
                        <h4 class="m-0">Manage Paper Tasks</h4>
                        <IconField>
                            <InputIcon>
                                <i class="pi pi-search" />
                            </InputIcon>
                            <InputText v-model="filters['global'].value" placeholder="Search..." />
                        </IconField>
                    </div>
                </template>
                <template #empty>No paper tasks found.</template>

                <Column field="name" header="Name" sortable style="min-width: 12rem"></Column>
                <Column field="subject_category" header="Subject Category" sortable style="min-width: 12rem">
                    <template #body="slotProps">
                        <Tag
                            v-if="slotProps.data.subject_category"
                            :value="slotProps.data.subject_category"
                            severity="info"
                            v-tooltip.top="getCategoryTooltip(slotProps.data.subject_category)"
                        />
                        <span v-else>-</span>
                    </template>
                </Column>
                <Column field="all" header="Keywords" sortable style="min-width: 12rem"></Column>
                <Column header="Time Range" sortable style="min-width: 14rem">
                    <template #body="slotProps">
                        <span v-if="slotProps.data.begin_date && slotProps.data.end_date">
                            {{ formatDateDisplay(slotProps.data.begin_date) }} - {{ formatDateDisplay(slotProps.data.end_date) }}
                        </span>
                        <span v-else>-</span>
                    </template>
                </Column>
                <Column field="enabled" header="Enabled" sortable style="min-width: 6rem">
                    <template #body="slotProps">
                        <Tag :value="slotProps.data.enabled ? 'Yes' : 'No'" :severity="slotProps.data.enabled ? 'success' : 'danger'" />
                    </template>
                </Column>
                <Column field="status" header="Status" sortable style="min-width: 6rem">
                    <template #body="slotProps">
                        <Tag :severity="getStatusSeverity(slotProps.data.status)" :value="getStatusLabel(slotProps.data.status)" />
                    </template>
                </Column>
                <Column :exportable="false" style="min-width: 20rem">
                    <template #body="slotProps">
                        <Button icon="pi pi-history" outlined rounded class="mr-2" @click="viewExecutions(slotProps.data)" v-tooltip="'View Executions'" severity="secondary" />
                        <Button icon="pi pi-play" outlined rounded class="mr-2" @click="executeTask(slotProps.data)" v-tooltip="'Execute'" :disabled="!slotProps.data.enabled" />
                        <Button
                            :icon="slotProps.data.enabled ? 'pi pi-pause' : 'pi pi-play-circle'"
                            outlined
                            rounded
                            class="mr-2"
                            @click="toggleTaskStatus(slotProps.data)"
                            :severity="slotProps.data.enabled ? 'warning' : 'success'"
                            v-tooltip="slotProps.data.enabled ? 'Disable' : 'Enable'"
                        />
                        <Button icon="pi pi-pencil" outlined rounded class="mr-2" @click="editTask(slotProps.data)" />
                        <Button icon="pi pi-trash" outlined rounded severity="danger" @click="confirmDeleteTask(slotProps.data)" />
                    </template>
                </Column>
            </DataTable>
        </div>

        <Dialog v-model:visible="taskDialog" :style="{ width: '600px' }" header="Task Details" :modal="true">
            <div class="flex flex-col gap-6">
                <div>
                    <label for="name" class="block font-bold mb-3">Name *</label>
                    <InputText id="name" v-model.trim="task.name" required="true" autofocus :invalid="submitted && !task.name" fluid />
                    <small v-if="submitted && !task.name" class="text-red-500">Name is required.</small>
                </div>
                <div>
                    <label for="description" class="block font-bold mb-3">Description (Optional)</label>
                    <Textarea id="description" v-model="task.description" rows="3" fluid />
                </div>
                <div>
                    <label for="subject_category" class="block font-bold mb-3">Subject Category (Optional)</label>
                    <Select id="subject_category" v-model="task.subject_category" :options="categories" optionLabel="name" optionValue="code" placeholder="Select a Category" filter :filterFields="['code', 'name', 'name_translated']" showClear fluid>
                        <template #option="slotProps">
                            <div class="flex flex-col">
                                <span class="font-bold">{{ slotProps.option.code }}</span>
                                <span class="text-sm text-gray-500">{{ slotProps.option.name_translated || slotProps.option.name }}</span>
                            </div>
                        </template>
                        <template #value="slotProps">
                            <div v-if="slotProps.value" class="flex align-items-center">
                                {{ getCategoryLabel(slotProps.value) }}
                            </div>
                            <span v-else>
                                {{ slotProps.placeholder }}
                            </span>
                        </template>
                    </Select>
                </div>
                <div>
                    <label for="all" class="block font-bold mb-3">Keywords (Optional)</label>
                    <Textarea id="all" v-model="task.all" rows="3" fluid />
                </div>
                <div>
                    <label for="time_range" class="block font-bold mb-3">Time Range (Optional)</label>
                    <div class="flex flex-col gap-2">
                        <DatePicker v-model="timeRangeDates" selectionMode="range" :manualInput="false" showIcon fluid placeholder="Select Date Range" />
                        <div class="flex gap-2">
                            <Button label="Last Month" size="small" severity="secondary" outlined @click="setQuickDate('month')" />
                            <Button label="Last Quarter" size="small" severity="secondary" outlined @click="setQuickDate('quarter')" />
                            <Button label="Last Year" size="small" severity="secondary" outlined @click="setQuickDate('year')" />
                        </div>
                    </div>
                </div>
                <div class="flex items-center gap-2">
                    <Checkbox v-model="task.enabled" :binary="true" inputId="enabled" />
                    <label for="enabled">Enable this task</label>
                </div>
            </div>

            <template #footer>
                <Button label="Cancel" icon="pi pi-times" text @click="hideDialog" />
                <Button label="Save" icon="pi pi-check" @click="saveTask" />
            </template>
        </Dialog>

        <Dialog v-model:visible="deleteTaskDialog" :style="{ width: '450px' }" header="Confirm" :modal="true">
            <div class="flex items-center gap-4">
                <i class="pi pi-exclamation-triangle !text-3xl" />
                <span v-if="task">Are you sure you want to delete <b>{{ task.name }}</b>?</span>
            </div>
            <template #footer>
                <Button label="No" icon="pi pi-times" text @click="deleteTaskDialog = false" />
                <Button label="Yes" icon="pi pi-check" @click="deleteTask" />
            </template>
        </Dialog>

        <Dialog v-model:visible="historyDialog" :style="{ width: '1100px' }" header="Execution History" :modal="true">
            <DataTable :value="executions" :loading="loadingExecutions" paginator :rows="10" :rowsPerPageOptions="[5, 10, 25]">
                <template #empty>No execution history found.</template>
                <Column field="celery_task_id" header="Task ID" style="width: 15%"></Column>
                <Column field="status" header="Status" style="width: 10%">
                    <template #body="slotProps">
                        <Tag :severity="getStatusSeverity(slotProps.data.status)" :value="getStatusLabel(slotProps.data.status)" />
                    </template>
                </Column>
                <Column field="created_at" header="Start Time" style="width: 15%">
                    <template #body="slotProps">
                        {{ new Date(slotProps.data.created_at).toLocaleString() }}
                    </template>
                </Column>
                <Column header="Progress" style="width: 15%">
                    <template #body="slotProps">
                        <div v-if="slotProps.data.total_pages > 0">
                            Page {{ slotProps.data.current_page }} / {{ slotProps.data.total_pages }}
                            <br/>
                            <small>({{ slotProps.data.total_items }} items)</small>
                        </div>
                        <div v-else>-</div>
                    </template>
                </Column>
                <Column header="Current Range" style="width: 20%">
                    <template #body="slotProps">
                        <div v-if="slotProps.data.current_start_date">
                            {{ new Date(slotProps.data.current_start_date).toLocaleDateString() }}
                            <span v-if="slotProps.data.current_end_date"> - {{ new Date(slotProps.data.current_end_date).toLocaleDateString() }}</span>
                        </div>
                        <div v-else>-</div>
                    </template>
                </Column>
                <Column field="runtime" header="Runtime (s)" style="width: 10%">
                    <template #body="slotProps">
                        {{ slotProps.data.runtime ? slotProps.data.runtime.toFixed(2) : '-' }}
                    </template>
                </Column>
                <Column field="result" header="Result" style="width: 15%">
                    <template #body="slotProps">
                        <div class="truncate max-w-xs" :title="slotProps.data.result">{{ slotProps.data.result }}</div>
                    </template>
                </Column>
            </DataTable>
        </Dialog>
    </div>
</template>
