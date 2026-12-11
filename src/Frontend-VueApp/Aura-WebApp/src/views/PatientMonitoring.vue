<script setup>
import AppIcon from '../components/AppIcon.vue'

// component logic
// declare some reactive state here.
import { computed, onMounted, ref, reactive } from 'vue'
import ECGChart from '@/components/ECGChart.vue'
import { getListCurrentMonitoredVitalSigns, getListPatientsForCurrentMonitoredSigns } from '../api.js'
import { monitoringDataFormatting} from '../format.js'

// the patient whose monitoring is shown, passed from GlobalMonitoring
const props = defineProps({
  patientName: { type: String, required: true },
})

const monitoring = ref([])
const patient = ref([])
const encounter_ids = ref([])
let monitored = ref([])
const loading = ref(true)
const error = ref('')
const monitoringPatient = ref(null)
const updating = ref(false)

async function load() {
  loading.value = !updating.value
  error.value = ''
  try {
    monitoring.value = await getListCurrentMonitoredVitalSigns()// ca ca marceh
    monitoring.value = await getListCurrentMonitoredVitalSigns()
    encounter_ids.value = monitoring.value[1]
    monitoring.value = monitoring.value[0]
    console.log("mon1 patient= ", monitoring.value)
    patient.value = await getListPatientsForCurrentMonitoredSigns(encounter_ids.value)
    console.log("pat = ", patient.value)
    monitored.value = await monitoringDataFormatting(monitoring.value, patient.value)
    console.log("mon2 = ", monitored.value)

    // getting only the patient monitoring
    monitoringPatient.value = monitored.value.find((m) => m.patient === props.patientName) ?? null
  }
    catch (e) {
    error.value = e.message
  } finally {
    loading.value = false
    updating.value = true
  }
}
onMounted(load)

setInterval(load, 1000)

// the monitored entry for the selected patient
// const patientMonitoring = computed(() => monitored.value.find((m) => m.patient === props.patientName) ?? null)

</script>

<template>
  <header class="page-header">
    <div class="heading">
      <h2 class="service-name">Service de réanimation</h2>
    </div>
    <div class="title-row">
      <div>
        <h1 class="page-title"> Détail patient : {{ patientName}}</h1>
      </div>
    </div>
  </header>

  <div class="monitoring-patient-box">
    <div v-if="loading">
      <p>diagram is loading</p>
    </div>

    <div v-else-if="monitoringPatient">
      <div class="constants-row">
        <div class="constant-card">
          <div class="constant-item">
            <h1>Spo2</h1>
            <h2>{{ Math.round(monitoringPatient['spo2'].data[monitoringPatient['spo2'].data.length - 1]*10)/10 }}</h2>
          </div>
        </div>

        <div class="constant-card" v-if="monitoringPatient['pa'].data != []">
          <div class="constant-item">
            <h1>PA</h1>
            <h2>{{ Math.round(monitoringPatient['pa'].data[monitoringPatient['pa'].data.length - 1]*10)/10 }}</h2>
          </div>
        </div>

        <div class="constant-card" v-if="monitoringPatient['etco2'].data != []">
          <div class="constant-item">
            <h1>ETCo2</h1>
            <h2>{{ Math.round(monitoringPatient['etco2'].data[monitoringPatient['etco2'].data.length - 1]*10)/10 }}</h2>
          </div>
        </div>
      </div>

      <div class="chart-wrapper">
        <ECGChart :ecgData="monitoringPatient['ecg']" />
      </div>

      <div class="chart-wrapper">
        <ECGChart :paData="monitoringPatient['pa']" />
      </div>

    </div>

    <p v-else>Aucun monitoring trouvé pour ce patient.</p>
  </div>

</template>

<style scoped>

.monitoring-patient-box {
  border: 5px solid #e9eaee; /* thin border around the box */
   border-radius: 8px; /* rounded corners */
   box-sizing: border-box;
   background: #fff; /* white background */
   padding: 20px 24px; /* space inside the box */
   width: 100%;
   height: 100%;
   display: flex;
   flex-direction: column;
}


.chart-wrapper {
  width: 100%;
  height: 40%;
  }

.constants-row {
  display: flex;
  flex-direction: row;
  gap: 24px;
  margin-bottom: 24px;
}

.constant-card {
  border: 5px solid #e9eaee;
  border-radius: 8px;
  box-sizing: border-box;
  flex: 0 0 auto;
  width: 10%;
  min-width: 120px;
  height: 96%;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  gap: 8px;
  padding: 12px 16px;
}

.constant-item {
  flex: 0 0 28%;
  min-height: 0;
  margin: 0;
  padding: 0;
  list-style: none;
  display: grid;
  grid-template-rows: auto 1fr;
}

.constant-card h1 {
  margin: 0;
  text-align: center;
  font-size: 16px;
  font-weight: 700;
  color: var(--color-text);
}

.constant-card h2 {
  margin: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 32px;
  font-weight: 700;
  color: var(--color-patient);
}

</style>
