<script setup>
import { ref, onMounted } from 'vue';
import { DashboardService } from '@/service/DashboardService';

const stats = ref({
    total_papers: 0,
    total_authors: 0,
    total_categories: 0,
    total_users: 0
});

onMounted(async () => {
    try {
        stats.value = await DashboardService.getStats();
    } catch (error) {
        console.error('Failed to fetch dashboard stats:', error);
    }
});
</script>

<template>
    <div class="col-span-12 lg:col-span-6 xl:col-span-3">
        <div class="card mb-0">
            <div class="flex justify-between mb-4">
                <div>
                    <span class="block text-muted-color font-medium mb-4">Total Papers</span>
                    <div class="text-surface-900 dark:text-surface-0 font-medium text-xl">{{ stats.total_papers }}</div>
                </div>
                <div class="flex items-center justify-center bg-blue-100 dark:bg-blue-400/10 rounded-border" style="width: 2.5rem; height: 2.5rem">
                    <i class="pi pi-file text-blue-500 !text-xl"></i>
                </div>
            </div>
        </div>
    </div>
    <div class="col-span-12 lg:col-span-6 xl:col-span-3">
        <div class="card mb-0">
            <div class="flex justify-between mb-4">
                <div>
                    <span class="block text-muted-color font-medium mb-4">Total Authors</span>
                    <div class="text-surface-900 dark:text-surface-0 font-medium text-xl">{{ stats.total_authors }}</div>
                </div>
                <div class="flex items-center justify-center bg-orange-100 dark:bg-orange-400/10 rounded-border" style="width: 2.5rem; height: 2.5rem">
                    <i class="pi pi-users text-orange-500 !text-xl"></i>
                </div>
            </div>
        </div>
    </div>
    <div class="col-span-12 lg:col-span-6 xl:col-span-3">
        <div class="card mb-0">
            <div class="flex justify-between mb-4">
                <div>
                    <span class="block text-muted-color font-medium mb-4">Total Categories</span>
                    <div class="text-surface-900 dark:text-surface-0 font-medium text-xl">{{ stats.total_categories }}</div>
                </div>
                <div class="flex items-center justify-center bg-cyan-100 dark:bg-cyan-400/10 rounded-border" style="width: 2.5rem; height: 2.5rem">
                    <i class="pi pi-tags text-cyan-500 !text-xl"></i>
                </div>
            </div>
        </div>
    </div>
    <div class="col-span-12 lg:col-span-6 xl:col-span-3">
        <div class="card mb-0">
            <div class="flex justify-between mb-4">
                <div>
                    <span class="block text-muted-color font-medium mb-4">Total Users</span>
                    <div class="text-surface-900 dark:text-surface-0 font-medium text-xl">{{ stats.total_users }}</div>
                </div>
                <div class="flex items-center justify-center bg-purple-100 dark:bg-purple-400/10 rounded-border" style="width: 2.5rem; height: 2.5rem">
                    <i class="pi pi-user text-purple-500 !text-xl"></i>
                </div>
            </div>
        </div>
    </div>
</template>
