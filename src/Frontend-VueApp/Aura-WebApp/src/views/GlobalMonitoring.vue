// in the global monitoring only some vital signs are shown : // ECG (courbe D2) // SpO2 // pression
artérielle (invasive ou non invasive): courbe quand invasive // ETCO2 si le patient est intubé
<script setup>
import AppIcon from '../components/AppIcon.vue'

// component logic
// declare some reactive state here.

import { computed, onMounted, ref, reactive } from 'vue'
import ECGChart from '@/components/ECGChart.vue'
import { getListCurrentMonitoredVitalSigns, getListPatientsForCurrentMonitoredSigns } from '../api.js'
import { monitoringDataFormatting } from '../format.js'

// defining the emit to be able to change page
const emit = defineEmits(['patient-monitoring'])

// hard-coded values for debugging. Will be different at the end for sure => connexion to make
// once the api calls are implemented
/*const ecgData1 = { date: [10, 7, 9, 11, 13, 15, 17], data: [5, 7, 3, 11, 9, 15, 5] }
const ecgData2 = { date: [1, 7, 5, 11, 2, 15, 17], data: [5, 7, 12, 11, 2, 15, 8] }

const paData1 = { date: [10, 7, 9, 11, 13, 15, 17], data: [800, 4, 6, 9, 12, 10, 7] }
const paData2 = { date: [1, 7, 5, 11, 2, 15, 17], data: [3, 9, 6, 8, 14, 11, 4] }

const nom_patient_1 = "Michel"
const nom_patent_2 = "Paulette"

const constData1 = { Spo2: 90, PA: 7 , ETCO2 : 100}
const constData2 = { Spo2: 85, PA: 6.7 }

const ecgDatas = reactive({ nom_patient_1: ecgData1, nom_patent_2: ecgData2 })
const paDatas = reactive({ nom_patient_1: paData1})
const constDatas = reactive( { nom_patient_1: constData1, nom_patent_2: constData2})*/

const monitoring = ref([])
const encounter_ids = ref([])
const patients = ref([])
let monitored = ref([])
const loading = ref(true)
const error = ref('')
const updating = ref(false)

async function load() {
  // so that when load is called the first time, it shows that is is loading
  // but when it is called to update the values it loads without showing the user they are waiting
  loading.value = !updating.value
  error.value = ''
  try {
    // getListCurrentMonitoredVitalSigns() renvoie [liste des buffers, liste des encounters id]
    monitoring.value = await getListCurrentMonitoredVitalSigns()
    encounter_ids.value = monitoring.value[1]
    monitoring.value = monitoring.value[0]
    console.log("mon1 = ", monitoring.value)
    console.log("enc = ", encounter_ids.value)
    patients.value = await getListPatientsForCurrentMonitoredSigns(encounter_ids.value)
    console.log("pat = ", patients.value)
    monitored.value = await monitoringDataFormatting(monitoring.value, patients.value)
    console.log("mon2 = ", monitored.value)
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

</script>
<!-- ptet que ce que j'ai fait etre a mettre en template?? -->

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

<!-- showing as a list of reports -->
  <div class="page-content">
    <div v-if="loading">
      <p>diagram is loading</p>
    </div>

    <div v-else-if="!error && monitored.length === 0">
      <p>there are no monitored people</p>
    </div>
    <li v-for="mon in loading ? [] : monitored" v-bind:key="mon">
      <!-- <li v-for="(value, patientKey) in ecgDatas" v-bind:key="patientKey"> -->
        <div class="monitoring-box">
          <div class="chart-wrapper">
          <!-- note pa : 1 seule val si non invasive => check render graphe à ce sujet.  -->
            <ECGChart class="vital-sign-value" :ecgData="mon['ecg']" :paData="mon['pa']" />
          </div>

          <div class="constant-card">
            <div class="constant-item">
              <h1>Spo2</h1>
              <h2>{{ Math.round(mon['spo2'].data[mon['spo2'].data.length - 1]*10)/10 }}</h2>
            </div>
          </div>


          <div class="constant-card">
            <div class="constant-item" v-if="mon['pa'].data != []">
              <h1>PA</h1>
              <h2>{{ Math.round(mon['pa'].data[mon['pa'].data.length - 1]*10)/10 }}</h2>
            </div>
          </div>

          <div class="constant-card">
            <div class="constant-item" v-if="mon['etco2'].data != []">
              <h1>ETCo2</h1>
              <h2>{{ Math.round(mon['etco2'].data[mon['etco2'].data.length - 1]*10)/10 }}</h2>
            </div>
          </div>



          <div class="patient-panel">
            <p>{{mon.patient}}</p>
            <button type="button" class="btn btn-small" @click="emit('patient-monitoring')">
              <AppIcon name="eye" :size="14" />
              Détails...
            </button>
          </div>
        </div>
      </li>
    </div>
 <!--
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
        comment <ECGChart class="vital-sign-value" v-for="i in monitored.length" :ecgData="monitored[i]['ecg']"/>
        <ECGChart class="vital-sign-value"
          :ecgData="mon['ecg']"/>
        comment <ECGChart class="vital-sign-value" :ecgData="ecgData"/>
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
  </li>-->

</template>

<!-- Note : a mettre dans le css?? à voir à la fin si mieux en termes de lisibilité -->
<style scoped>
.monitoring-box {
  border: 5px solid #e9eaee; /* thin border around the box */
  border-radius: 8px; /* rounded corners */
  box-sizing: border-box;
  background: #fff; /* white background */
  padding: 20px 24px; /* space inside the box */
  width: 100%;
  height: clamp(160px, 30vh, 240px); /* scales with screen height */
  display: flex;
  flex-direction: row;
  align-items: stretch;
  gap: 24px;
  overflow: hidden; /* nothing renders outside the box */
}

/*for the chart*/
.chart-wrapper {
  flex: 0 0 50%; /* basis of half the box; shrinks only if the card + button don't fit */
  min-width: 0;
  display: flex;
  flex-direction: column;
}

/* patient name + button on the right: centered column, no card look */
.patient-panel {
  flex: 0 0 auto;
  margin-left: auto; /* pinned to the right edge whether there are 2 or 3 cards */
  display: flex;
  flex-direction: column;
  justify-content: center; /* centered in height */
  align-items: center; /* centered in width */
  gap: 8px;
}

.patient-panel p {
  font-size:16px;
  font-weight: 700;
  color: var(--color-text)
}
/*could be in the css file? */
.constant-card {
  border: 5px solid #e9eaee; /* thin border around the box */
  border-radius: 8px; /* rounded corners */
  box-sizing: border-box;
  flex: 0 0 auto; /* never grows or shrinks: width is fixed, not content-driven */
  width: clamp(100px, 10vw, 40%); /* same fixed width for every card, scales with screen */
  display: flex;
  flex-direction: column;
  justify-content: center; /* centers the items vertically in the card */
  align-items: center; /* centers the items horizontally in the card */
  gap: 8px;
  padding: 12px 16px;
}

.constant-item {
  flex: 0 0 28%; /* fixed share of the card height, same size/position for 2 or 3 items */
  min-height: 0;
  margin: 0;
  padding: 0;
  list-style: none;
  display: grid;
  grid-template-rows: auto 1fr; /* h1 on top, h2 fills and centers in the rest */
}

.constant-card h1 {
  margin: 0;
  text-align: center; /* h1 centered horizontally at the top of the item */
  font-size: 16px;
  font-weight: 700;
  color: var(--color-text);
}

.constant-card h2{
  margin: 0;
  display: flex;
  align-items: center; /* centers the value vertically in the remaining space */
  justify-content: center; /* centers the value horizontally */
  font-size: 32px;
  font-weight: 700;
  color: var(--color-patient);
}
</style>
