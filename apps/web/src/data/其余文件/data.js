import {incomeGrading,savingsGrading} from './humanLevels.js'
import {stageOne1,stageOne2,stageTwo1,stageTwo2,stageTwo3} from './lifeStage.js'
// const tabs=[微观至宏观层级,粒子层，大小分子层，生物层，群体架构层，天体层]
const personal={
  "能量来源":{
    "外向":{
        "$count":10
    },
    "内向":{
        "$count":10
    }
  },
  "信息获取":{
    "逻辑":{
        "$count":10
    },
    "感受":{
        "$count":10
    }
  },
  "决策方式":{
    "理性":{
        "$count":10
    },
    "感性":{
        "$count":10
    }
  },
  "生活方式":{
    "判断":{
        "$count":10
    },
    "感觉":{
        "$count":10
    }
  },
}
export const occupation={
  "美术、工艺与设计":{
    "产品设计师":{
      "$count":10
    },
    "平面设计师":{
      "$count":10
    },
    "网页设计师":{
      "$count":10
    },
    "动画设计师":{
      "$count":10
    },
    "插画师":{
      "$count":10
    },
    "摄影师":{
      "$count":10
    },
    "其他":{
      "$count":10
    }
  },
  "金融与法律":{
    "金融分析师":{
      "$count":10
    },
    "金融交易员":{
      "$count":10
    },
    "会计师":{
      "$count":10
    },
    "律师":{
      "$count":10
    },
    "其他":{
      "$count":10
    }
  },
  "医疗与护理":{
    "医生":{
      "$count":10
    },
    "护士":{
      "$count":10
    },
    "其他":{
      "$count":10
    }
  },
  "生产、贸易与制造":{
    "工程师":{
      "$count":10
    },
    "机械师":{
      "$count":10
    },
    "制造工程师":{
      "$count":10
    },
    "其他":{
      "$count":10
    }
  },
  "销售与市场":{
    "销售代表":{
      "$count":10
    }
  }
}
export const personData=[
  {
    circlesize:'1%',
    num:1,  
    size:40, 
    name:'自我',
    color:'#ef4136'
  },
  {
    circlesize:'15%',
    num:30,  
    size:15, 
    name:'父母',
    color:'#72baa7'
  },
  {
    circlesize:'15%',
    num:30,  
    size:15, 
    name:'兄弟姐妹',
    color:'#72baa7'
  },
  {
    circlesize:'15%',
    num:30,  
    size:15, 
    name:'配偶',
    color:'#72baa7'
  }
]
export const worldData=[
  {
    circlesize:'1%',
    num:1,  
    size:40, 
    name:'太阳',
    color:'#ef4136'
  },
  {
    circlesize:'15%',
    num:30,  
    size:15, 
    name:'水星',
    color:'#72baa7'
  },
  {
    circlesize:'25%',
    num:40,  
    size:15, 
    name:'金星',
    color:'#c88400'
  },
  {
    circlesize:'35%',
    num:50,  
    size:15, 
    name:'地球',
    color:'#00BFFF'
  },
  {
    circlesize:'45%',
    num:60,  
    size:15, 
    name:'火星',
    color:'#FF5809'
  },
  {
    circlesize:'55%',
    num:70,  
    size:20, 
    name:'木星',
    color:'#e0861a'
  },
  {
    circlesize:'65%',
    num:80,  
    size:20, 
    name:'土星',
    color:'#33a3dc'
  },
  {
    circlesize:'75%',
    num:90,  
    size:20, 
    name:'天王星',
    color:'#8f4b4a'
  },
  {
    circlesize:'85%',
    num:100,  
    size:20, 
    name:'海王星',
    color:'#afb4db'
  }
]
export const titleList = [
  {
    text: "before 18",
  },
  {
    text: "after 18",
  }
]
export const optionList = [
  stageOne1,
  stageOne2,
  stageTwo1,
  stageTwo2,
  stageTwo3
]
const physical={
  name:'生理', 
  value: 20 , 
  children:[]
}

const emotional={
  name:'心理', 
  value: 20 , 
  children:[]
}

const connection={
  name:'人际关系', 
  value: 20 , 
  children:[]
}
export const personKnow={ 
      name: '个人认知', 
      value: 40,
      children: [
        physical,
        emotional,
        connection
      ]
    }

const politics={
  name:'政治', 
  value: 20 , 
  children:[]
}

const economy={
  name:'经济', 
  value: 20 , 
  children:[]
}

const law={
  name:'法律', 
  value: 20 , 
  children:[]
}

export const socialKnow={ 
      name: '社会认知', 
      value: 40,
      children: [
        politics,
        economy,
        law
      ]
    }

