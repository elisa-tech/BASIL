/// <reference types="cypress" />
import '../support/e2e.js'
import fixture from '../fixtures/api.json'
import constants from '../fixtures/consts.json'

describe('Native multi-root railway workflow', { defaultCommandTimeout: 20000 }, () => {
  it('creates roots, searches and pins an existing item, and keeps snippet boundaries independent', () => {
    const component = { ...fixture.first, api: 'Multi-root railway ' + Date.now(), library: 'native-roots' }
    delete component.raw_specification_url
    const roots = []
    const title = 'Railway stopping margin ' + Date.now()
    let componentId
    let specification
    let requirementId
    let requirementRootId
    let delayedRootsReady = false
    cy.viewport(1440, 900)
    cy.login_admin()
    cy.get('#btn-add-sw-component').click()
    cy.fill_form_api('0', 'add', component, true, false)
    cy.intercept('POST', '**/apis').as('createNativeComponent')
    cy.get('#btn-modal-api-confirm').click()
    cy.wait('@createNativeComponent').then(({ request, response }) => {
      expect(request.body).not.to.have.property('raw-specification-url')
      expect(response.statusCode).to.eq(201)
      componentId = response.body.id
      cy.visit(constants.app_base_url + '/mapping/' + componentId)
    })
    cy.get('#btn-manage-traceability-roots', { timeout: 20000 }).click()
    cy.contains('No traceability roots have been configured.').should('be.visible')
    cy.intercept('POST', '**/mapping/roots').as('createNativeRoot')
    for (const index of [0, 1]) {
      cy.get('#traceability-document-title').type('Railway source ' + index)
      cy.get('#traceability-document-url').type(fixture.first.raw_specification_url)
      cy.contains('button', 'Add root').click()
      cy.wait('@createNativeRoot').then(({ response }) => {
        expect(response.statusCode).to.eq(201)
        roots.push(response.body.id)
        cy.contains('strong', '#' + response.body.id + ' ·').closest('.pf-v5-u-py-md')
          .contains('button', 'Manage snippets').click()
        cy.contains('h3', 'Document snippets · root #' + response.body.id).should('exist')
      })
      cy.get('#traceability-root-snippet-specification').invoke('text').then((text) => {
        expect(text.length).to.be.greaterThan(100)
        specification = text
        const offset = index === 0 ? 0 : 25
        cy.get('#traceability-root-snippet-text').clear()
          .type(text.slice(offset, offset + 20), { parseSpecialCharSequences: false })
          .should('have.value', text.slice(offset, offset + 20))
        cy.get('#traceability-root-snippet-offset').clear().type(String(offset))
      })
      cy.intercept('POST', '**/mapping/roots/snippets').as('createIndependentSnippet')
      cy.contains('button', 'Add snippet').click()
      cy.wait('@createIndependentSnippet').then(({ request, response }) => {
        expect(response.statusCode, JSON.stringify({
          root: request.body['root-id'], section: request.body.section,
          offset: request.body.offset, result: response.body
        })).to.eq(201)
        cy.contains('p', '#' + response.body.id + ' · offset ' + response.body.offset).should('exist')
      })
      cy.contains('button', 'Close snippets').click()
    }
    cy.then(() => {
      cy.get('[aria-label="Revision for root ' + roots[0] + '"]').select('1')
      cy.contains('strong', '#' + roots[0] + ' ·').closest('.pf-v5-u-py-md')
        .contains('button', 'Save revision').click()
      cy.contains('Current selection: Pinned revision 1').scrollIntoView().should('be.visible')
      cy.contains('strong', '#' + roots[0] + ' ·').closest('.pf-v5-u-py-md')
        .contains('button', 'Manage snippets').click()
    })
    cy.contains('button', 'Assign work item to snippet').click()
    cy.contains('button', 'Mapping Section').click()
    cy.then(() => cy.get('#input-mapping-section').should('have.value', specification.slice(0, 20)))
    cy.get('#input-mapping-offset').should('have.value', '0')
    cy.get('[aria-label="mapping sw requirement modal"]').find('button[aria-label="Close"]').click()
    cy.get('[aria-label="mapping sw requirement modal"]').should('not.exist')
    cy.window().then((window) => cy.request({
      method: 'POST', url: constants.api_base_url + '/mapping/api/sw-requirements',
      body: {
        'user-id': window.localStorage.getItem('uId'), token: window.localStorage.getItem('uToken'),
        'api-id': componentId, 'root-id': roots[0], section: specification.slice(60, 80), offset: 60, coverage: 100,
        'sw-requirement': { title, description: 'Emergency braking preserves the stopping margin.' }
      }
    })).then((response) => {
      expect(response.status).to.eq(201)
      expect(response.body.version).to.eq('1.1')
      requirementId = response.body.sw_requirement.id
    })
    cy.get('#btn-manage-traceability-roots').scrollIntoView().click({ scrollBehavior: 'center' })
    cy.get('#traceability-root-type').select('sw-requirement')
    cy.get('#traceability-root-search').type(title)
    cy.get('#traceability-root-id').contains('option', title).should('exist')
    cy.then(() => cy.get('#traceability-root-id').select(String(requirementId)))
    cy.get('#traceability-root-version').contains('option', 'Revision 1').should('exist')
    cy.get('#traceability-root-version').select('1')
    cy.contains('button', 'Add root').click()
    cy.wait('@createNativeRoot').then(({ response }) => {
      expect(response.statusCode).to.eq(201)
      expect(response.body.work_item_version).to.eq(1)
      requirementRootId = response.body.id
      cy.on('window:confirm', () => true)
      cy.intercept({ method: 'GET', url: '**/mapping/roots?*', times: 1 }, (request) => {
        request.continue((response) => {
          expect(response.body.map((root) => root.id)).to.include(requirementRootId)
          delayedRootsReady = true
          response.setDelay(4000)
        })
      }).as('olderRootsSnapshot')
      cy.intercept('PUT', '**/mapping/roots').as('pinBeforeRemoval')
      cy.contains('strong', '#' + roots[0] + ' ·').closest('.pf-v5-u-py-md')
        .contains('button', 'Save revision').click()
    })
    cy.wait('@pinBeforeRemoval').its('response.statusCode').should('eq', 200)
    cy.wrap(null).should(() => expect(delayedRootsReady).to.eq(true))
    cy.intercept('DELETE', '**/mapping/roots').as('removeNativeRoot')
    cy.then(() => cy.contains('strong', '#' + requirementRootId + ' ·').closest('.pf-v5-u-py-md')
      .contains('button', 'Remove').click())
    cy.wait('@removeNativeRoot').then(({ request, response }) => {
      expect(request.body['root-id']).to.eq(requirementRootId)
      expect(response.statusCode, JSON.stringify(response.body)).to.eq(200)
    })
    cy.window().then((window) => cy.request({
      method: 'GET', url: constants.api_base_url + '/mapping/roots',
      qs: {
        'api-id': componentId, 'user-id': window.localStorage.getItem('uId'),
        token: window.localStorage.getItem('uToken')
      }
    })).then((response) => {
      expect(response.status).to.eq(200)
      expect(response.body.map((root) => root.id)).not.to.include(requirementRootId)
    })
    cy.wait('@olderRootsSnapshot')
    cy.then(() => cy.contains('strong', '#' + requirementRootId + ' ·').should('not.exist'))
    cy.get('[aria-label="Close"]').last().click()
    cy.then(() => cy.get('#select-active-traceability-root').find('option[value="' + requirementRootId + '"]').should('not.exist'))
    cy.get('#select-active-traceability-root').select('')
    cy.intercept('GET', '**/mapping/root/dynamic-view?*').as('allRootDynamicView')
    cy.get(constants.mapping.select_view_id).select('dynamic-view', { force: true })
    cy.wait('@allRootDynamicView').then(({ response }) => {
      expect(response.statusCode).to.eq(200)
      expect(response.body.root_views).to.have.length(2)
      cy.get('[data-traceability-root="' + roots[0] + '"]').within(() => {
        cy.contains(title).should('exist')
        cy.get('[data-unassigned-snippet="0"]').should('exist')
        cy.get('[data-unassigned-snippet="25"]').should('not.exist')
      })
      cy.get('[data-traceability-root="' + roots[1] + '"]').within(() => {
        cy.contains(title).should('not.exist')
        cy.get('[data-unassigned-snippet="25"]').should('exist')
        cy.get('[data-unassigned-snippet="0"]').should('not.exist')
      })
    })
  })
})
