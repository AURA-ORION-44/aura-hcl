// in the global monitoring only some vital signs are shown :
// ECG (courbe D2)
// SpO2
// pression artérielle (invasive ou non invasive): courbe quand invasive
// ETCO2 si le patient est intubé
<script setup>
import { ref } from 'vue'
import AppIcon from '../components/AppIcon.vue'




// component logic
// declare some reactive state here.

import ECGChart from '@/components/ECGChart.vue';
import BarChart from '@/components/BarChart.vue';

// defining the emit to be able to change page
const emit = defineEmits(['patient-monitoring'])

const ecgData = { date: [5, 7, 9, 11, 13, 15, 17], data: [5, 7, 3, 11, 9, 15, 5] };
const spo2 = 90;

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

<!--<BarChart/>-->
<div class="monitoring-box">

 <div class="chart-wrapper">
   <ECGChart class="vital-sign-value" :ecgData="ecgData"/>
 </div>

 <div class="constant-card">
   <p>SPO2</p>
   <!-- trouver le moyen d'y mettre une data -->
   <p> :spo2</p>
 </div>
 <button type="button" class="btn btn-small " @click="emit('patient-monitoring')" >
   <AppIcon name="eye" :size="14" />
   Afficher le détail...
 </button>

</div>


</template>

<style scoped>
.monitoring-box {
  border: 5px solid #e9eaee;      /* thin border around the box */
  border-radius: 8px;      /* rounded corners */
  box-sizing: border-box;
  background: #fff;                /* white background */
  padding: 20px 24px;              /* space inside the box */
  width: 100%;
  height: 200px;
  display: flex;
  flex-direction: row;
  align-items: stretch;
  gap: 24px;
}

/*for the chart*/
.chart-wrapper {
  width: 50%;            /* exactly half of the box's inner width */
  min-width: 0;
  display: flex;
  flex-direction: column;
}

/*could be in the css file? */
.constant-card {

  border: 5px solid #e9eaee;      /* thin border around the box */
  border-radius: 8px;      /* rounded corners */
  display: flex;
  flex-direction: columns


}
</style>
