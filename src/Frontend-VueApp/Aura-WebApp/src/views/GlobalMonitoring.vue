// in the global monitoring only some vital signs are shown :
// ECG (courbe D2)
// SpO2
// pression artérielle (invasive ou non invasive): courbe quand invasive
// ETCO2 si le patient est intubé
<script setup>
import ECGChart from '@/components/ECGChart.vue'
import { computed, onMounted, ref } from 'vue'
import { getListCurrentMonitoredVitalSigns, getListPatientsForCurrentMonitoredSigns } from '../api.js'
import { monitoringDataFormatting } from '../format.js'

const monitoring = ref([])
const patients = ref([])
let monitored = ref([])
const loading = ref(true)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    monitoring.value = await getListCurrentMonitoredVitalSigns()
    console.log("mon1 = ", monitoring.value)
    patients.value = await getListPatientsForCurrentMonitoredSigns(monitoring.value)
    console.log("pat = ", patients.value)
    monitored.value = await monitoringDataFormatting(monitoring.value, patients.value)
    console.log("mon2 = ", monitored.value)
  }
    catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
  }
}
onMounted(load)

</script>

<template>
  <header class="page-header">
    <div class="heading">
      <h2 class="service-name">Service de réanimation</h2>
    </div>
    <div class="title-row">
      <div>
        <h1 class="page-title">Service de monitoring global</h1>
      </div>
    </div>
  </header>

  <div class="page-content">
    <div v-if="loading">
      <p>diagram is loading</p>
    </div>
    <div v-else-if="!error && monitored.length === 0">
      <p>there are no monitored people</p>
    </div>
    <div v-for="mon in loading ? [] : monitored">
      <div>
        <p class="vital-sign-label"> Patient : </p>
        <p class="vital-sign-value"> {{ mon['patient'] }} </p>
      </div>
      <div>
        <p class="vital-sign-label">Diagramme d'ECG:</p>
        <!--<ECGChart class="vital-sign-value" v-for="i in monitored.length" :ecgData="monitored[i]['ecg']"/>-->
        <ECGChart class="vital-sign-value"
          :ecgData="mon['ecg']"/>
        <!--<ECGChart class="vital-sign-value" :ecgData="ecgData"/>-->
      </div>

      <div>
        <p class="vital-sign-label"> SPO2 : </p>
        <p class="vital-sign-value"> {{ mon['spo2'].data[mon['spo2'].data.length - 1] }} </p>
      </div>

      <div>
        <p class="vital-sign-label"> PA : </p>
        <p class="vital-sign-value"> {{ mon['pa'].data[mon['pa'].data.length - 1] }} </p>
      </div>

      <div>
        <p class="vital-sign-label"> ETCO2 : </p>
        <p class="vital-sign-value"> {{ mon['etco2'].data[mon['etco2'].data.length - 1] }} </p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.vital-sign-label {
  height: 36px;
  padding: 0 12px;
  font-weight: 500;
}
.vital-sign-value {
  height: 30px;
  padding: 0 12px;
  font-weight: 500;
}
</style>
